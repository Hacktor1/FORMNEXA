"""Project routes: owner-scoped workspace operations and public discovery.

All mutations derive the owner from the validated session and query with
``owner_user_id``; a foreign slug is a plain 404.  Public routes filter on
``status='published' AND visibility IN ('public','unlisted')`` so private and
draft projects are never exposed.
"""
from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.api.auth import get_current_session, require_csrf_session
from app.core.config import settings
from app.db.models import AuthSession, Project
from app.schemas.studio import StudioUpdate
from app.db.session import get_db
from app.schemas.asset import (
    AssetAdmin,
    AssetAdminList,
    AssetPublicList,
    AssetUpdateRequest,
)
from app.schemas.content import (
    CatalogResponse,
    ContentType,
    ProjectCreateRequest,
    ProjectDetail,
    ProjectListResponse,
    ProjectMetaResponse,
    ProjectSort,
    ProjectStatus,
    ProjectUpdateRequest,
    Visibility,
    WorkspaceResponse,
)
from app.services.asset_delivery import PREVIEW_FORMATS, stream_asset
from app.services.asset_service import (
    admin_asset_response,
    create_asset,
    delete_asset,
    get_owned_asset,
    get_owned_project,
    get_public_project_assets,
    list_owned_assets,
    public_asset_response,
    update_asset,
)
from app.services.asset_validation import (
    AssetQuotaError,
    AssetStorageError,
    AssetValidationError,
)
from app.services.learn import public_guides
from app.services.component_search import search_components
from app.services.content import (
    ContentConflict,
    ContentValidation,
    catalog,
    create_project,
    delete_project,
    get_public_project,
    list_creator_public_projects,
    list_owned_projects,
    list_public_projects,
    project_detail,
    project_list_response,
    project_meta,
    fork_release,
    publish_project,
    unpublish_project,
    update_project,
    workspace_summary,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("/guides/search")
def guides(response: Response, q: str = Query("", max_length=100),
           level: str = Query("", pattern="^(beginner|intermediate|advanced)?$"),
           offset: int = Query(0, ge=0, le=1000000), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "private, no-store"
    return public_guides(db, q, level, offset)


@router.get("/components/search")
def components(response: Response, q: str = Query(min_length=2, max_length=100),
               offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "private, no-store"
    if len(q.strip()) < 2:
        raise HTTPException(422, "Invalid component query")
    return search_components(db, q.strip(), offset)



@router.post("", response_model=ProjectDetail, status_code=status.HTTP_201_CREATED)
def create_project_endpoint(
    payload: ProjectCreateRequest,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    try:
        project = create_project(db, session.user, payload)
    except ContentConflict as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.detail)
    except ContentValidation as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.detail)
    return project_detail(project)


@router.get("/me", response_model=ProjectListResponse)
def read_my_projects(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    status: ProjectStatus | None = Query(None, description="Filter by project status"),
    visibility: Visibility | None = Query(None, description="Filter by project visibility"),
    db: Session = Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    rows, total = list_owned_projects(
        db,
        user_id=session.user.id,
        limit=limit,
        offset=offset,
        status=status,
        visibility=visibility,
    )
    return project_list_response(
        rows=rows,
        total=total,
        limit=limit,
        offset=offset,
        query=None,
        creator=None,
    )


@router.get("/me/{slug}", response_model=ProjectDetail)
def read_my_project(
    slug: str,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project_detail(project)


@router.get("/me/{slug}/studio")
def studio_read(slug: str, response: Response, db: Session = Depends(get_db),
                session: AuthSession = Depends(get_current_session)):
    response.headers["Cache-Control"] = "private, no-store"
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(404, "Project not found")
    return dict(revision=project.studio_revision, assembly=project.studio, project_id=project.id)


@router.post("/me/{slug}/studio")
def studio_save(slug: str, payload: StudioUpdate, response: Response, db: Session = Depends(get_db),
                session: AuthSession = Depends(require_csrf_session)):
    response.headers["Cache-Control"] = "private, no-store"
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(404, "Project not found")
    # One fixed-size working copy, independent from public releases or their timestamps.
    revision = db.scalar(update(Project).where(
        Project.id == payload.project_id, Project.slug == slug,
        Project.owner_user_id == session.user.id, Project.studio_revision == payload.revision,
    ).values(studio=payload.assembly.model_dump() if payload.assembly else None,
             studio_revision=Project.studio_revision + 1, updated_at=Project.updated_at
             ).returning(Project.studio_revision).execution_options(synchronize_session=False))
    if revision is None:
        db.rollback()
        raise HTTPException(409, "Reload Studio before saving")
    db.commit()
    return dict(revision=revision)


@router.get("/me/{slug}/assets", response_model=AssetAdminList)
def list_my_project_assets(
    slug: str,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    assets = list_owned_assets(db, project)
    return AssetAdminList(assets=[admin_asset_response(asset, project) for asset in assets])


@router.post(
    "/me/{slug}/assets",
    response_model=AssetAdmin,
    status_code=status.HTTP_201_CREATED,
)
async def upload_my_project_asset(
    slug: str,
    file: UploadFile = File(...),
    studio_project_id: int | None = Form(None, ge=1, le=2**63-1),
    display_name: str | None = Form(default=None),
    description: str | None = Form(default=None),
    sort_order: int | None = Form(default=None, ge=0, le=1_000_000),
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    try:
        asset = create_asset(
            db,
            project,
            upload=file,
            studio_project_id=studio_project_id,
            filename=file.filename or "",
            display_name=display_name,
            description=description,
            sort_order=sort_order,
        )
    except AssetValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    except AssetQuotaError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    except AssetStorageError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    finally:
        await file.close()
    return admin_asset_response(asset, project)


@router.get("/me/{slug}/assets/{asset_id}", response_model=AssetAdmin)
def read_my_project_asset(
    slug: str,
    asset_id: int,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    asset = get_owned_asset(db, project, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return admin_asset_response(asset, project)


@router.patch("/me/{slug}/assets/{asset_id}", response_model=AssetAdmin)
def update_my_project_asset(
    slug: str,
    asset_id: int,
    payload: AssetUpdateRequest,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    asset = get_owned_asset(db, project, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return admin_asset_response(update_asset(db, asset, payload), project)


@router.delete("/me/{slug}/assets/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_project_asset(
    slug: str,
    asset_id: int,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    asset = get_owned_asset(db, project, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    delete_asset(db, asset)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/{slug}/assets/{asset_id}/download")
def download_my_project_asset(
    slug: str,
    asset_id: int,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    asset = get_owned_asset(db, project, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    try:
        # Owner access is private, but infected content is blocked even for
        # the owner.  Pending/failed rows remain visible so the owner can
        # diagnose or delete the item; public endpoints never use this flag.
        return stream_asset(
            asset,
            inline=False,
            allow_quarantine=asset.scan_state in {"pending", "failed"},
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found") from exc


@router.get("/me/{slug}/assets/{asset_id}/preview")
def preview_my_project_asset(
    slug: str,
    asset_id: int,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    asset = get_owned_asset(db, project, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    if asset.format not in PREVIEW_FORMATS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Preview not available"
        )
    try:
        return stream_asset(asset, inline=True)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found") from exc


@router.patch("/me/{slug}", response_model=ProjectDetail)
def update_my_project(
    slug: str,
    payload: ProjectUpdateRequest,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    try:
        updated = update_project(db, project, payload)
    except ContentConflict as exc:
        raise HTTPException(status_code=409, detail=exc.detail)
    except ContentValidation as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.detail)
    return project_detail(updated)


@router.post("/me/{slug}/publish", response_model=ProjectDetail)
def publish_my_project(
    slug: str,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    try:
        return project_detail(publish_project(db, project))
    except ContentConflict as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.detail)


@router.post("/me/{slug}/unpublish", response_model=ProjectDetail)
def unpublish_my_project(
    slug: str,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project_detail(unpublish_project(db, project))


@router.delete("/me/{slug}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_project(
    slug: str,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    try:
        delete_project(db, project)
    except ContentConflict as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.detail)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "",
    response_model=ProjectListResponse,
)
def list_public_projects_endpoint(
    q: str | None = Query(default=None, max_length=200),
    creator: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=120),
    content_type: ContentType | None = Query(default=None),
    sort: ProjectSort = Query(default="created"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    # Keep the public surface narrow: no user/creator ids and no private rows.
    rows, total = list_public_projects(
        db,
        query=q,
        creator_slug=creator,
        category_slug=category,
        content_type=content_type,
        sort=sort,
        limit=limit,
        offset=offset,
    )
    return project_list_response(
        rows=rows,
        total=total,
        limit=limit,
        offset=offset,
        query=q,
        creator=creator,
        category=category,
        content_type=content_type,
        sort=sort,
    )


@router.get("/meta", response_model=ProjectMetaResponse)
def read_project_meta(db: Session = Depends(get_db)):
    return project_meta(db)


@router.get("/catalog", response_model=CatalogResponse)
def read_catalog(db: Session = Depends(get_db)):
    return catalog(db)


@router.get("/{slug}", response_model=ProjectDetail)
def read_public_project(
    slug: str,
    db: Session = Depends(get_db),
):
    project = get_public_project(db, slug)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project_detail(project)


@router.get("/{slug}/assets", response_model=AssetPublicList)
def read_public_project_assets(
    slug: str,
    db: Session = Depends(get_db),
):
    result = get_public_project_assets(db, slug)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    project, assets = result
    return AssetPublicList(assets=[public_asset_response(asset) for asset in assets])

@router.post("/{slug}/releases/{number}/fork", response_model=ProjectDetail, status_code=201)
def fork_project(
    slug: str, number: int,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    try:
        result = fork_release(db, session.user, slug, number)
    except ContentConflict as exc:
        raise HTTPException(status_code=409, detail=exc.detail)
    if result is None:
        raise HTTPException(status_code=404, detail="Release not found")
    return project_detail(result)

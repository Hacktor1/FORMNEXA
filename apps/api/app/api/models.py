"""Model listing, public detail and owner lifecycle endpoints.

Public routes remain backwards compatible: listing returns published/public
models, detail returns published public/unlisted models, and private/draft
models are indistinguishable from missing slugs.  Owner routes are scoped to
the authenticated session and never accept an owner id from the client.
"""
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import select

from app.api.auth import get_current_session, require_csrf_session
from app.db.models import AuthSession, Model
from app.db.session import get_db
from app.schemas.models import (
    ModelCreateRequest,
    ModelFileSummary,
    ModelListResponse,
    ModelPublishRequest,
    ModelUpdateRequest,
    OwnerModelDetail,
)
from app.services.asset_validation import (
    AssetQuotaError,
    AssetValidationError,
)
from app.services.content import ContentConflict, ContentValidation
from app.services.model_dto import model_file_summaries, owner_model_detail
from app.services.model_files import (
    ModelFileConflict,
    delete_model_file,
    file_response,
    open_model_file,
    upload_model_file,
)
from app.services.model_lifecycle import (
    create_model,
    delete_model,
    get_owned_model,
    get_public_model,
    list_owned_models,
    list_public_models,
    model_summary,
    publish_model,
    public_model_detail,
    unpublish_model,
    update_model,
)

models_router = APIRouter(prefix="/models", tags=["models"])

PREVIEW_3D_FORMATS = ("glb", "gltf")


def _serialize_model(
    model: Model, *, include_files: bool = False, include_status: bool = False
) -> dict:
    data = {
        "id": model.id,
        "slug": model.slug,
        "title": model.title,
        "description": model.description,
        "category": model.category.slug if model.category else None,
        "author": model.author.display_name if model.author else None,
        "author_slug": model.author.slug if model.author else None,
        "license": (
            {
                "name": model.license.name,
                "commercial_use": model.license.commercial_use,
                "modification_allowed": model.license.modification_allowed,
                "attribution_required": model.license.attribution_required,
                "source_url": model.license.source_url,
            }
            if model.license
            else None
        ),
        "thumbnail": model.thumbnail,
        "preview_file": model.preview_file,
    }
    if include_status:
        data["status"] = model.status
    if include_files:
        files = sorted(model.model_files, key=lambda file: file.id)
        # Prefer the current primary 3D file for the preview slot; legacy
        # file rows and future superseded files fall back to any 3D file.
        three_d_file = next(
            (
                file
                for file in files
                if file.purpose == "primary"
                and file.is_current
                and file.format in PREVIEW_3D_FORMATS
            ),
            next(
                (file for file in files if file.format in PREVIEW_3D_FORMATS),
                None,
            ),
        )
        data["files"] = [
            {
                "id": file.id,
                "filename": file.filename,
                "format": file.format,
                "size": file.size,
                "created_at": file.created_at.isoformat() if file.created_at else None,
            }
            for file in files
        ]
        # The public URL is intentionally null until a safe file-serving
        # route exists.  Do not invent storage paths or download URLs.
        data["preview3d"] = {
            "supported_formats": list(PREVIEW_3D_FORMATS),
            "format": three_d_file.format if three_d_file else None,
            "url": None,
        }
        data["created_at"] = (
            model.created_at.isoformat() if model.created_at else None
        )
        data["updated_at"] = (
            model.updated_at.isoformat() if model.updated_at else None
        )
        data["visibility"] = model.visibility
    return data


@models_router.get("")
def list_models(
    q: str | None = Query(
        default=None,
        max_length=200,
        description="Search term matched (case-insensitively) against slug, title and description",
    ),
    category: str | None = Query(
        default=None,
        max_length=120,
        description="Filter by category slug",
    ),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db),
):
    """Return one page of public models plus the total number of matches."""
    rows, total = list_public_models(
        db,
        query=q,
        category=category,
        limit=limit,
        offset=offset,
    )
    return {
        "count": len(rows),
        "total": total,
        "limit": limit,
        "offset": offset,
        "query": q or None,
        "category": category,
        "models": [_serialize_model(model) for model in rows],
    }


# Owner routes must be declared before "/{slug}" so "me" is not treated as a
# public model slug.  Every mutation is authenticated and CSRF-protected; the
# user id comes only from the server-side session.
@models_router.post(
    "/me",
    response_model=OwnerModelDetail,
    status_code=status.HTTP_201_CREATED,
)
def create_my_model(
    payload: ModelCreateRequest,
    db=Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    try:
        model = create_model(db, session.user, payload)
    except ContentValidation as exc:
        raise HTTPException(status_code=422, detail=exc.detail) from exc
    except ContentConflict as exc:
        raise HTTPException(status_code=409, detail=exc.detail) from exc
    owned = get_owned_model(db, model.slug, session.user.id)
    if owned is None:  # pragma: no cover - create just committed the row
        raise HTTPException(status_code=404, detail="Model not found")
    return owner_model_detail(owned)


@models_router.get("/me", response_model=ModelListResponse)
def list_my_models(
    q: str | None = Query(default=None, max_length=200),
    status: str | None = Query(default=None, pattern="^(draft|published)$"),
    visibility: str | None = Query(
        default=None, pattern="^(private|unlisted|public)$"
    ),
    category: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    rows, total = list_owned_models(
        db,
        user_id=session.user.id,
        limit=limit,
        offset=offset,
        status=status,
        visibility=visibility,
        query=q,
        category=category,
    )
    return ModelListResponse(
        count=len(rows),
        total=total,
        limit=limit,
        offset=offset,
        query=q or None,
        category=category,
        models=[model_summary(model) for model in rows],
    )


@models_router.get("/me/{slug}", response_model=OwnerModelDetail)
def get_my_model(
    slug: str,
    db=Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    model = get_owned_model(db, slug, session.user.id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    return owner_model_detail(model)


@models_router.patch("/me/{slug}", response_model=OwnerModelDetail)
def update_my_model(
    slug: str,
    payload: ModelUpdateRequest,
    db=Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    model = get_owned_model(db, slug, session.user.id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    try:
        updated = update_model(db, model, payload)
    except ContentValidation as exc:
        raise HTTPException(status_code=422, detail=exc.detail) from exc
    except ContentConflict as exc:
        raise HTTPException(status_code=409, detail=exc.detail) from exc
    return owner_model_detail(updated)


@models_router.post("/me/{slug}/publish", response_model=OwnerModelDetail)
def publish_my_model(
    slug: str,
    payload: ModelPublishRequest | None = None,
    db=Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    model = get_owned_model(db, slug, session.user.id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    visibility = payload.visibility if payload is not None else "public"
    try:
        publish_model(db, model, visibility)
    except ContentConflict as exc:
        raise HTTPException(status_code=409, detail=exc.detail) from exc
    owned = get_owned_model(db, slug, session.user.id)
    if owned is None:  # pragma: no cover - publish just committed
        raise HTTPException(status_code=404, detail="Model not found")
    return owner_model_detail(owned)


@models_router.post("/me/{slug}/unpublish", response_model=OwnerModelDetail)
def unpublish_my_model(
    slug: str,
    db=Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    model = get_owned_model(db, slug, session.user.id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    try:
        updated = unpublish_model(db, model)
    except ContentConflict as exc:
        raise HTTPException(status_code=409, detail=exc.detail) from exc
    return owner_model_detail(updated)


@models_router.delete("/me/{slug}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_model(
    slug: str,
    db=Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    model = get_owned_model(db, slug, session.user.id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    delete_model(db, model)
    return None


def _owner_model(db, slug: str, session: AuthSession) -> Model:
    model = get_owned_model(db, slug, session.user.id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    return model


@models_router.post(
    "/me/{slug}/files",
    response_model=OwnerModelDetail,
    status_code=status.HTTP_201_CREATED,
)
def upload_my_model_file(
    slug: str,
    purpose: str = Query(
        default="primary",
        pattern="^(primary|source|preview)$",
        description="File role: primary model, source, or preview",
    ),
    file: UploadFile = File(...),
    db=Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    model = _owner_model(db, slug, session)
    try:
        uploaded = upload_model_file(db, model, file, purpose)  # type: ignore[arg-type]
    except AssetValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    except AssetQuotaError as exc:
        raise HTTPException(status_code=403, detail=exc.detail) from exc
    except ModelFileConflict as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    # Reload after commit so the DTO includes all current/superseded files.
    owned = _owner_model(db, slug, session)
    if uploaded.id is None:  # pragma: no cover - database always assigns it
        raise HTTPException(status_code=500, detail="Model file was not created")
    return owner_model_detail(owned)


@models_router.get(
    "/me/{slug}/files",
    response_model=list[ModelFileSummary],
)
def list_my_model_files(
    slug: str,
    db=Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    model = _owner_model(db, slug, session)
    return model_file_summaries(model)


@models_router.delete(
    "/me/{slug}/files/{file_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_my_model_file(
    slug: str,
    file_id: int,
    db=Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    model = _owner_model(db, slug, session)
    try:
        delete_model_file(db, model, file_id)
    except HTTPException:
        raise
    return None


@models_router.get(
    "/me/{slug}/files/{file_id}/download",
)
def download_my_model_file(
    slug: str,
    file_id: int,
    db=Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    model = _owner_model(db, slug, session)
    file, stream = open_model_file(db, model, file_id, preview=False)
    return file_response(file, stream, inline=False)


@models_router.get(
    "/me/{slug}/files/{file_id}/preview",
)
def preview_my_model_file(
    slug: str,
    file_id: int,
    db=Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    model = _owner_model(db, slug, session)
    file, stream = open_model_file(db, model, file_id, preview=True)
    return file_response(file, stream, inline=True)


@models_router.get(
    "/{slug}/files/{file_id}/download",
)
def download_public_model_file(
    slug: str,
    file_id: int,
    db=Depends(get_db),
):
    """Download a file from a published model, following the public policy."""
    model = get_public_model(db, slug)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    file, stream = open_model_file(
        db, model, file_id, preview=False, public=True
    )
    return file_response(file, stream, inline=False)


@models_router.get(
    "/{slug}/files/{file_id}/preview",
)
def preview_public_model_file(
    slug: str,
    file_id: int,
    db=Depends(get_db),
):
    """Preview a GLB file from a published model; other formats are 404."""
    model = get_public_model(db, slug)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    file, stream = open_model_file(
        db, model, file_id, preview=True, public=True
    )
    return file_response(file, stream, inline=True)


@models_router.get("/{slug}")
def get_model(
    slug: str,
    db=Depends(get_db),
):
    """Return a single public model by slug, including file metadata.

    Draft/private models are indistinguishable from missing models: the status
    and visibility predicates are part of the query so the response is always
    a 404.  Published unlisted models are reachable by direct slug.
    """
    model = get_public_model(db, slug)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    return public_model_detail(model)

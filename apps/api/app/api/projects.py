"""Project routes: owner-scoped workspace operations and public discovery.

All mutations derive the owner from the validated session and query with
``owner_user_id``; a foreign slug is a plain 404.  Public routes filter on
``status='published' AND visibility IN ('public','unlisted')`` so private and
draft projects are never exposed.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_session, require_csrf_session
from app.db.models import AuthSession
from app.db.session import get_db
from app.schemas.content import (
    ProjectCreateRequest,
    ProjectDetail,
    ProjectListResponse,
    ProjectUpdateRequest,
)
from app.services.content import (
    ContentConflict,
    create_project,
    delete_project,
    get_owned_project,
    get_public_project,
    list_owned_projects,
    list_public_projects,
    project_detail,
    project_list_response,
    publish_project,
    unpublish_project,
    update_project,
)

router = APIRouter(prefix="/projects", tags=["projects"])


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
    return project_detail(project)


@router.get("/me", response_model=ProjectListResponse)
def read_my_projects(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    rows, total = list_owned_projects(
        db, user_id=session.user.id, limit=limit, offset=offset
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
    return project_detail(update_project(db, project, payload))


@router.post("/me/{slug}/publish", response_model=ProjectDetail)
def publish_my_project(
    slug: str,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    project = get_owned_project(db, slug, session.user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project_detail(publish_project(db, project))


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


@router.get("", response_model=ProjectListResponse)
def list_public_projects_endpoint(
    q: str | None = Query(default=None, max_length=200),
    creator: str | None = Query(default=None, max_length=120),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    # Keep the public surface narrow: no user/creator ids and no private rows.
    rows, total = list_public_projects(
        db,
        query=q,
        creator_slug=creator,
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
    )


@router.get("/{slug}", response_model=ProjectDetail)
def read_public_project(
    slug: str,
    db: Session = Depends(get_db),
):
    project = get_public_project(db, slug)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project_detail(project)
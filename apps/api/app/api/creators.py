"""Creator identity routes.

Public profiles expose only creator-facing fields.  Mutations use the
authenticated session and act on ``/me``; the server never accepts a user id or
creator id from the body as proof of ownership.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.auth import get_current_session, require_csrf_session
from app.db.models import AuthSession, Author, CreatorFollow
from app.db.session import get_db
from app.schemas.content import (
    ContentType,
    CreatorCreateRequest,
    CreatorPublic,
    CreatorUpdateRequest,
    ProjectListResponse,
    ProjectSort,
)
from app.services.content import (
    ContentConflict,
    creator_public,
    creator_summary,
    followed_updates,
    create_creator,
    get_creator_for_user,
    get_public_creator,
    list_creator_public_projects,
    project_list_response,
    update_creator,
)

router = APIRouter(prefix="/creators", tags=["creators"])


@router.post("", response_model=CreatorPublic, status_code=status.HTTP_201_CREATED)
def create_creator_endpoint(
    payload: CreatorCreateRequest,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    try:
        creator = create_creator(db, session.user, payload)
    except ContentConflict as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.detail)
    return creator_public(creator)


@router.get("/me", response_model=CreatorPublic)
def read_my_creator(
    db: Session = Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    creator = get_creator_for_user(db, session.user.id)
    if creator is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Creator profile not found")
    return creator_public(creator)


@router.patch("/me", response_model=CreatorPublic)
def update_my_creator(
    payload: CreatorUpdateRequest,
    db: Session = Depends(get_db),
    session: AuthSession = Depends(require_csrf_session),
):
    creator = get_creator_for_user(db, session.user.id)
    if creator is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Creator profile not found")
    return creator_public(update_creator(db, creator, payload))


@router.get("/{slug}/projects", response_model=ProjectListResponse)
def read_creator_projects(
    slug: str,
    q: str | None = None,
    category: str | None = None,
    content_type: ContentType | None = None,
    sort: ProjectSort = "created",
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    creator = get_public_creator(db, slug)
    if creator is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Creator not found")
    rows, total = list_creator_public_projects(
        db,
        creator_author_id=creator.id,
        query=q,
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
        creator=slug,
        category=category,
        content_type=content_type,
        sort=sort,
    )


@router.get("/{slug}", response_model=CreatorPublic)
def read_creator(
    slug: str,
    db: Session = Depends(get_db),
):
    creator = get_public_creator(db, slug)
    if creator is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Creator not found")
    return creator_public(creator)


@router.get("/me/following")
def following(
    offset: int = Query(0, ge=0, le=1000000),
    db: Session = Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    rows = db.scalars(select(Author).join(CreatorFollow, CreatorFollow.author_id == Author.id)
                      .where(CreatorFollow.user_id == session.user.id, Author.slug.is_not(None))
                      .order_by(Author.display_name, Author.id).offset(offset).limit(21)).all()
    return {
        "creators": [creator_summary(row) for row in rows[:20]],
        "more": len(rows) > 20,
        "projects": followed_updates(db, [row.id for row in rows[:20]]),
    }


def _target(db, slug, session):
    author = get_public_creator(db, slug)
    if author is None:
        raise HTTPException(status_code=404, detail="Creator not found")
    if author.user_id == session.user.id:
        raise HTTPException(status_code=409, detail="Cannot follow your own profile")
    return session.user.id, author.id


@router.get("/{slug}/follow")
def follow_status(slug: str, db: Session = Depends(get_db),
                  session: AuthSession = Depends(get_current_session)):
    return {"following": db.get(CreatorFollow, _target(db, slug, session)) is not None}


@router.post("/{slug}/follow")
def follow(slug: str, db: Session = Depends(get_db),
           session: AuthSession = Depends(require_csrf_session)):
    user_id, author_id = _target(db, slug, session)
    if db.get(CreatorFollow, (user_id, author_id)) is None:
        db.add(CreatorFollow(user_id=user_id, author_id=author_id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if db.get(CreatorFollow, (user_id, author_id)) is None:
                raise HTTPException(status_code=409, detail="Creator changed")
    return {"following": True}


@router.delete("/{slug}/follow")
def unfollow(slug: str, db: Session = Depends(get_db),
             session: AuthSession = Depends(require_csrf_session)):
    user_id, author_id = _target(db, slug, session)
    db.execute(delete(CreatorFollow).where(
        CreatorFollow.user_id == user_id, CreatorFollow.author_id == author_id))
    db.commit()
    return {"following": False}

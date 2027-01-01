"""Public threads, one reply level. All author identities come from the session."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.auth import _cookie_name, _rate_limit, require_csrf_session
from app.db.models import AuthSession, ProjectComment as Comment, ProjectRelease
from app.db.session import get_db
from app.services.auth import find_session
from app.services.content import creator_summary, get_creator_for_user, get_public_project

router = APIRouter(prefix="/projects/{slug}/comments", tags=["discussion"])


Kind = Literal["comment", "suggestion", "correction", "translation"]


class Message(BaseModel):
    kind: Kind = "comment"
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    body: str = Field(min_length=1, max_length=2000, pattern=r"^[^\x00]*$")
    parent_id: int | None = Field(default=None, gt=0, le=2147483647)
    version: int | None = Field(default=None, gt=0, le=2147483647)


def public(db, slug):
    project = get_public_project(db, slug)
    if not project or project.visibility != "public":
        raise HTTPException(404, "Discussion unavailable")
    return project


def visible(db, comment_id):
    row = db.get(Comment, comment_id)
    if not row or row.hidden:
        return None
    if row.parent_id:
        parent = db.get(Comment, row.parent_id)
        if not parent or parent.hidden or parent.project_id != row.project_id:
            return None
    return row


@router.get("")
def discussion(slug: str, request: Request, offset: int = Query(0, ge=0, le=1000000),
               kind: Kind | None = None,
               db: Session = Depends(get_db)):
    project = public(db, slug)
    raw = request.cookies.get(_cookie_name())
    current = find_session(db, raw) if raw else None
    uid = current[1].id if current else None
    query = select(Comment).options(joinedload(Comment.author)).where(
        Comment.project_id == project.id, Comment.hidden.is_(False))
    threads = query.where(Comment.kind == kind) if kind else query
    roots = db.scalars(threads.where(Comment.parent_id.is_(None)).order_by(
        Comment.id.desc()).offset(offset).limit(11)).all()
    replies = db.scalars(query.where(Comment.parent_id.in_([r.id for r in roots[:10]]))
                         .order_by(Comment.id)).all()

    def dto(row):
        return dict(id=row.id, kind=row.kind, body=row.body, version=row.version, created_at=row.created_at,
                    creator=creator_summary(row.author),
                    can_hide=bool(uid and uid in (project.owner_user_id, row.author.user_id)))
    return {"more": len(roots) > 10, "threads": [
        dict(**dto(root), replies=[dto(r) for r in replies if r.parent_id == root.id])
        for root in roots[:10]]}


@router.post("", status_code=201)
def post(slug: str, payload: Message, db: Session = Depends(get_db),
         session: AuthSession = Depends(require_csrf_session)):
    project = public(db, slug)
    author = get_creator_for_user(db, session.user.id)
    if not author or not session.user.email_verified_at:
        raise HTTPException(403, "Verified creator required")
    _rate_limit([(f"discussion:{session.user.id}", 10, 60)])
    version = payload.version
    if payload.parent_id:
        if payload.kind != "comment":
            raise HTTPException(422, "Only root messages can be contributions")
        parent = visible(db, payload.parent_id)
        if not parent or parent.project_id != project.id or parent.parent_id:
            raise HTTPException(404, "Thread unavailable")
        version = parent.version
        if db.scalar(select(Comment.id).where(Comment.parent_id == parent.id,
                     Comment.hidden.is_(False)).offset(49).limit(1)):
            raise HTTPException(409, "Thread full")
    if version and not db.get(ProjectRelease, (project.id, version)):
        raise HTTPException(404, "Release unavailable")
    row = Comment(kind=payload.kind, project_id=project.id, author_id=author.id, parent_id=payload.parent_id,
                  body=payload.body, version=version)
    db.add(row)
    db.flush()
    from app.services.inbox import notify_discussion
    notify_discussion(db, project, row, session.user.id, parent if payload.parent_id else None)
    db.commit()
    return {"id": row.id}


@router.delete("/{comment_id}", status_code=204)
def hide(slug: str, comment_id: int, db: Session = Depends(get_db),
         session: AuthSession = Depends(require_csrf_session)):
    project = public(db, slug)
    row = visible(db, comment_id)
    if not row or row.project_id != project.id or session.user.id not in (
            project.owner_user_id, row.author.user_id):
        raise HTTPException(404, "Comment unavailable")
    row.hidden = True
    db.commit()

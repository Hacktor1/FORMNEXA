"""Explicitly scoped personal data actions. Never serialize ORM objects wholesale."""
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, SecretStr
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.auth import _rate_limit, require_csrf_session
from app.api.collections import listing
from app.db.models import (Author, AuthSession, CreatorFollow, InboxSettings, Model,
                           Notification, Project, ProjectComment)
from app.db.session import get_db
from app.services.auth import verify_user_password
from app.services.content import creator_public, get_creator_for_user

router = APIRouter(prefix="/privacy", tags=["privacy"])


class Confirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    password: SecretStr


def confirmed(payload: Confirmation, session: AuthSession = Depends(require_csrf_session)):
    user = session.user
    _rate_limit([(f"privacy:{user.id}", 5, 300)])
    if not verify_user_password(user, payload.password.get_secret_value()):
        raise HTTPException(403, "Confirmation failed")
    return user


@router.post("/export")
def export(response: Response, db: Session = Depends(get_db), user=Depends(confirmed)):
    response.headers["Cache-Control"] = "private, no-store"
    creator = get_creator_for_user(db, user.id)
    prefs = db.get(InboxSettings, user.id)
    follows = select(Author.slug).join(CreatorFollow).where(CreatorFollow.user_id == user.id)
    comments = select(ProjectComment).join(Author).where(Author.user_id == user.id)
    result = dict(
        email=user.email, display_name=user.display_name,
        creator=creator_public(creator) if creator else None,
        following=list(db.scalars(follows)), collections=listing(db, user.id, False),
        notifications=dict(releases=bool(prefs and prefs.releases),
                           discussion=bool(prefs and prefs.discussion)),
        comments=[dict(body=row.body, kind=row.kind, created_at=row.created_at,
                       version=row.version, hidden=row.hidden) for row in db.scalars(comments)],
    )
    for name, entity in (("models", Model), ("projects", Project)):
        owned = select(entity).where(entity.owner_user_id == user.id)
        result[name] = [dict(title=row.title, slug=row.slug, description=row.description,
                             status=row.status, visibility=row.visibility,
                             **({"hardware": row.hardware, "guide": row.guide, "studio": row.studio} if entity is Project else {})) for row in db.scalars(owned)]
    return result


@router.post("/clear-activity", status_code=204)
def clear_activity(db: Session = Depends(get_db), user=Depends(confirmed)):
    for entity in (CreatorFollow, InboxSettings, Notification):
        db.execute(delete(entity).where(entity.user_id == user.id))
    db.commit()


@router.post("/archive")
def download_archive(response: Response, db: Session = Depends(get_db), user=Depends(confirmed)):
    from fastapi.encoders import jsonable_encoder
    from fastapi.responses import StreamingResponse
    from starlette.background import BackgroundTask
    from app.services.account_files import build_archive

    _rate_limit([(f"archive:{user.id}", 2, 300)])
    metadata = jsonable_encoder(export(response, db, user))
    archive = build_archive(db, user.id, metadata)
    return StreamingResponse(iter(lambda: archive.read(256 * 1024), b""),
                             media_type="application/zip", background=BackgroundTask(archive.close),
                             headers={"Cache-Control": "private, no-store",
                                      "Content-Disposition": 'attachment; filename="formnexa.zip"'})


class Removal(Confirmation):
    confirmation: str


@router.post("/remove", status_code=204)
def remove_account(payload: Removal, response: Response, db: Session = Depends(get_db),
                   session: AuthSession = Depends(require_csrf_session)):
    from app.api.auth import _clear_session_cookie
    from app.services.erasure import erase

    if not payload or payload.confirmation != "DELETE":
        raise HTTPException(422, "Explicit confirmation required")
    erase(db, confirmed(payload, session))
    _clear_session_cookie(response)

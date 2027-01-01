"""Private activity, filtered against current access even after delivery."""
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.auth import get_current_session, require_csrf_session
from app.api.discussion import visible
from app.db.models import AuthSession, CreatorFollow, InboxSettings, Notification, Project
from app.db.session import get_db
from app.services.content import _all_project_assets_clean_condition

router = APIRouter(prefix="/inbox", tags=["inbox"])


class Preferences(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    releases: bool
    discussion: bool


@router.get("")
def inbox(response: Response, db: Session = Depends(get_db),
          session: AuthSession = Depends(get_current_session)):
    response.headers["Cache-Control"] = "private, no-store"
    uid = session.user.id
    settings = db.get(InboxSettings, uid)
    items = []
    rows = select(Notification, Project).join(Project).where(
        Notification.user_id == uid, Project.visibility == "public",
        Project.status == "published", _all_project_assets_clean_condition()
    ).order_by(Notification.id.desc()).limit(50)
    for event, project in db.execute(rows):
        if event.comment_id:
            if not settings or not settings.discussion or not visible(db, event.comment_id):
                continue
        elif not settings or not settings.releases or not db.get(
                CreatorFollow, (uid, project.creator_author_id)):
            continue
        items.append(dict(id=event.id, title=project.title, slug=project.slug,
                          version=event.version, seen=event.seen))
    return dict(releases=bool(settings and settings.releases),
                discussion=bool(settings and settings.discussion), items=items)


@router.post("", status_code=204)
def configure(payload: Preferences, db: Session = Depends(get_db),
              session: AuthSession = Depends(require_csrf_session)):
    uid = session.user.id
    db.merge(InboxSettings(user_id=uid, **payload.model_dump()))
    mine = delete(Notification).where(Notification.user_id == uid)
    if not payload.releases:
        db.execute(mine.where(Notification.version.is_not(None)))
    if not payload.discussion:
        db.execute(mine.where(Notification.comment_id.is_not(None)))
    db.commit()


@router.post("/{event_id}/read", status_code=204)
def mark_read(event_id: int, db: Session = Depends(get_db),
              session: AuthSession = Depends(require_csrf_session)):
    event = db.scalar(select(Notification).filter_by(id=event_id, user_id=session.user.id))
    if not event:
        raise HTTPException(404, "Notification unavailable")
    event.seen = True
    db.commit()

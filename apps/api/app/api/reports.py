"""Only private receipts are visible over HTTP. Review requires operator database access."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.discussion import visible
from app.db.models import Project
from app.api.auth import get_current_session, require_csrf_session
from app.db.models import AuthSession, ContentReport
from app.db.session import get_db
from app.services.content import get_public_project
from app.services.model_lifecycle import get_public_model
from app.services.rate_limit import rate_limiter

router = APIRouter(prefix="/reports", tags=["reports"])


class ReportInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: Literal["model", "project", "comment"]
    slug: str = Field(min_length=1, max_length=256)
    reason: Literal["spam", "rights", "unsafe", "other"]
    details: str = Field(default="", max_length=1000, pattern=r"^[^\x00]*$")


@router.post("", status_code=202)
def report(payload: ReportInput, db: Session = Depends(get_db),
           session: AuthSession = Depends(require_csrf_session)):
    if not session.user.email_verified_at:
        raise HTTPException(403, "Verify your email first")
    uid = session.user.id
    allowed, retry = rate_limiter.try_consume([(f"report:{uid}", 10, 3600)])
    if not allowed:
        raise HTTPException(429, "Too many reports", headers={"Retry-After": str(retry)})
    lookup = get_public_model if payload.kind == "model" else get_public_project
    if payload.kind == "comment":
        key = payload.slug
        target = visible(db, int(key)) if key.isascii() and key.isdigit() and len(key) <= 9 else None
        parent = db.get(Project, target.project_id) if target else None
        if not parent or parent.visibility != "public" or not get_public_project(db, parent.slug):
            raise HTTPException(404, "Content unavailable")
    else:
        target = lookup(db, payload.slug)
    if not target:
        raise HTTPException(404, "Content unavailable")
    fields = dict(reporter_id=uid, kind=payload.kind, target_id=target.id, status="open")
    existing = select(ContentReport.id).filter_by(**fields)
    if db.scalar(existing) is None:
        db.add(ContentReport(**fields, slug=payload.slug, reason=payload.reason, details=payload.details))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if db.scalar(existing) is None:
                raise
    return {"accepted": True}


@router.get("/me")
def receipts(response: Response, before: int | None = Query(None, gt=0, le=2147483647),
             db: Session = Depends(get_db), session: AuthSession = Depends(get_current_session)):
    response.headers["Cache-Control"] = "private, no-store"
    query = select(ContentReport).filter_by(reporter_id=session.user.id)
    if before:
        query = query.where(ContentReport.id < before)
    rows = db.scalars(query.order_by(ContentReport.id.desc()).limit(21)).all()
    return dict(more=len(rows) > 20, items=[
        dict(id=r.id, kind=r.kind, slug=r.slug, status=r.status, created_at=r.created_at)
        for r in rows[:20]])

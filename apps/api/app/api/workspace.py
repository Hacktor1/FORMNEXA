"""Authenticated workspace summary endpoint.

The endpoint never accepts an owner id: the user is derived from the session,
so a client cannot request another user's projects or counts.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.auth import get_current_session
from app.db.models import AuthSession
from app.db.session import get_db
from app.schemas.content import WorkspaceResponse
from app.services.content import workspace_summary

router = APIRouter(prefix="/workspace", tags=["workspace"])


@router.get("", response_model=WorkspaceResponse)
def read_workspace(
    db: Session = Depends(get_db),
    session: AuthSession = Depends(get_current_session),
):
    return workspace_summary(db, session.user.id)
"""API router group (PHASE 0)."""
from fastapi import APIRouter

from app.api.assets import router as assets_router
from app.api.creators import router as creators_router
from app.api.models import models_router
from app.api.projects import router as projects_router
from app.api.collections import router as collections_router
from app.api.release_files import router as release_files_router
from app.api.discussion import router as discussion_router
from app.api.inbox import router as inbox_router
from app.api.privacy import router as privacy_router
from app.api.reports import router as reports_router
from app.api.workspace import router as workspace_router

api_router = APIRouter(prefix="/api")
api_router.include_router(models_router, tags=["models"])
api_router.include_router(creators_router, tags=["creators"])
api_router.include_router(projects_router, tags=["projects"])
api_router.include_router(workspace_router, tags=["workspace"])
api_router.include_router(assets_router, tags=["assets"])
api_router.include_router(reports_router)
api_router.include_router(discussion_router)
api_router.include_router(inbox_router)
api_router.include_router(privacy_router)
api_router.include_router(release_files_router)
api_router.include_router(collections_router)

__all__ = ["api_router"]

"""API router group (PHASE 0)."""
from fastapi import APIRouter

from app.api.creators import router as creators_router
from app.api.models import models_router
from app.api.projects import router as projects_router

api_router = APIRouter(prefix="/api")
api_router.include_router(models_router, tags=["models"])
api_router.include_router(creators_router, tags=["creators"])
api_router.include_router(projects_router, tags=["projects"])

__all__ = ["api_router"]

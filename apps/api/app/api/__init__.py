"""API router group (PHASE 0)."""
from fastapi import APIRouter

from app.api.models import models_router

api_router = APIRouter(prefix="/api")
api_router.include_router(models_router, tags=["models"])

__all__ = ["api_router"]

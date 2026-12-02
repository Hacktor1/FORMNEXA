"API router group (PHASE 0)."
from fastapi import APIRouter

from app.api.health import health_router
from app.api.models import models_router

api_router = APIRouter(prefix="/api")
# Mount /healthz at the top level of the api group so it is reachable
# directly at /healthz (w/o the future /api prefix).
api_router.include_router(health_router, tags=["system"])
api_router.include_router(models_router, tags=["models"])

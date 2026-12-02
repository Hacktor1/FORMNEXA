"""FastAPI application factory for FORMNEXA (PHASE 0)."""
from fastapi import FastAPI

from app.core.config import settings
from app.core.middleware import add_middleware

# Route blueprints (imported directly to avoid circular imports)
from app.api.health import health_router
from app.api.models import models_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="FORMNEXA API",
        description="3D Model Discovery Platform – PHASE 0 foundation",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
    )

    # ── middleware (CORS, timeouts, request id) ─────────────────
    add_middleware(app)

    # ── routers ────────────────────────────────────────────────
    # Mount the full /api group so the models endpoint lands at /api/models
    # (and not at the bare /models registered by models_router).
    from app.api import api_router

    app.include_router(api_router)

    @app.get("/", include_in_schema=False)
    async def root():
        return {
            "name": "FORMNEXA",
            "version": "0.1.0",
            "environment": settings.app_env,
            "docs": "/docs (disabled) – OpenAPI + /healthz",
        }

    return app


app = create_app()

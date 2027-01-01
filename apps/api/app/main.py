"""FastAPI application factory for FORMNEXA (PHASE 1.4)."""
from contextlib import asynccontextmanager
import threading

from fastapi import FastAPI, Request

from app.core.body_limit import BodyLimitMiddleware
from app.core.config import settings, validate_email_startup
from app.core.middleware import add_middleware
from app.core.public_traffic import PublicTraffic
from app.services.scan_service import scan_worker_loop

# Route blueprints (imported directly to avoid circular imports).
from app.api.health import health_router  # prefix "" -> /healthz
from app.api.auth import router as auth_router
from app.api.google_login import router as google_router
from app.api import api_router  # prefix "/api" -> /api/models


def create_app() -> FastAPI:
    validate_email_startup()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        thread: threading.Thread | None = None
        stop_event = threading.Event()
        if settings.scan_worker_enabled:
            # The scanner worker owns the quarantine queue.  It is a daemon so
            # an API shutdown cannot hang; the DB lease still recovers rows
            # claimed by a dead process.
            thread = threading.Thread(
                target=scan_worker_loop,
                args=(stop_event,),
                name="formnexa-scan-worker",
                daemon=True,
            )
            thread.start()
        try:
            yield
        finally:
            if thread is not None:
                stop_event.set()
                thread.join(timeout=5)

    # Docs are enabled only outside production/staging so the local
    # verification and development builds expose OpenAPI, while production
    # stays closed.  The root endpoint reports the actual state.
    docs_enabled = settings.app_env not in {"production", "staging"}

    app = FastAPI(
        title="FORMNEXA API",
        description="3D Model Discovery Platform – PHASE 0 foundation",
        version="0.1.0",
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    # ── middleware (CORS, timeouts, request id) ─────────────────
    add_middleware(app)

    # ── routers ────────────────────────────────────────────────
    # Models endpoint lives inside the /api group (prefix="/api").
    app.include_router(api_router)

    # Health endpoint at the root (NOT inside the /api group).
    app.include_router(health_router)

    # Authentication routes.  Public auth responses must never be cached by
    # browsers or intermediaries; the session cookie itself is HttpOnly.
    app.include_router(auth_router, prefix="/api/auth")
    app.include_router(google_router, prefix="/api/auth")

    @app.middleware("http")
    async def _no_store_auth_responses(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/auth"):
            response.headers["Cache-Control"] = "no-store, max-age=0"
            response.headers["Pragma"] = "no-cache"
        return response

    @app.get("/", include_in_schema=False)
    async def root():
        return {
            "name": "FORMNEXA",
            "version": "0.1.0",
            "environment": settings.app_env,
            "docs": "/docs" if settings.app_env not in {"production", "staging"} else "/docs (disabled)",
            "health": "/healthz",
        }

    # Outermost cap: no middleware above it may consume or buffer the body
    # before the hard byte limit runs.
    app.add_middleware(BodyLimitMiddleware)
    # Only wraps headers and GET budgets. Never reads a request body.
    app.add_middleware(PublicTraffic)

    return app


app = create_app()

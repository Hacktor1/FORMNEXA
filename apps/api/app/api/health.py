"""System health and database connectivity endpoints (PHASE 0)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db  # sync get_db -> Session
from app.services.scanner import get_scanner

health_router = APIRouter(prefix="/healthz", tags=["system"])


@health_router.get("")
def health_check(db: Session = Depends(get_db)):
    """Basic reachability + DB round-trip.

    Returns 200 when the API is alive and the database is reachable;
    503 otherwise.
    """
    try:
        db.execute(text("SELECT 1"))
        scanner = get_scanner()
        return {
            "status": "ok",
            "service": settings.app_name,
            "environment": settings.app_env,
            "database": "reachable",
            "scanner": "reachable" if scanner.health() else "unavailable",
        }
    except Exception as exc:  # pragma: no cover - depends on env
        raise HTTPException(status_code=503, detail="unhealthy") from exc


@health_router.get("/scanner")
def scanner_health():
    """Dedicated scanner probe; the main health stays up for API restarts."""
    try:
        healthy = get_scanner().health()
    except Exception:
        healthy = False
    if not healthy:
        raise HTTPException(status_code=503, detail="scanner unavailable")
    return {"status": "ok", "scanner": "reachable"}

"""Model listing endpoint (PHASE 0)."""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db

models_router = APIRouter(prefix="/models", tags=["models"])


@models_router.get("")
def list_models(db: Session = Depends(get_db)):
    """Return every model row in the database (id, slug, title)."""
    rows = db.execute(
        text(
            "SELECT id, slug, title FROM models ORDER BY id"
        )
    ).fetchall()
    return {"count": len(rows), "models": [dict(r._mapping) for r in rows]}

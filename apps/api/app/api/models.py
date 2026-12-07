"""Model listing endpoint (PHASE 1).

Supports the minimal search/filter surface needed by the frontend:
free-text search over slug/title/description and filtering by category
slug.  A larger query language is deferred to PHASE 3.  The response also
includes the metadata the model cards need (author, license and public
media references).
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Category, Model
from app.db.session import get_db

models_router = APIRouter(prefix="/models", tags=["models"])


@models_router.get("")
def list_models(
    q: str | None = Query(
        default=None,
        max_length=200,
        description="Search term matched (case-insensitively) against slug, title and description",
    ),
    category: str | None = Query(
        default=None,
        max_length=120,
        description="Filter by category slug",
    ),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Return models matching the optional filters."""
    stmt = (
        select(Model)
        .options(
            selectinload(Model.category),
            selectinload(Model.author),
            selectinload(Model.license),
        )
    )

    if q and q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Model.slug.ilike(like),
                Model.title.ilike(like),
                Model.description.ilike(like),
            )
        )

    if category:
        stmt = stmt.join(Category, Model.category_id == Category.id).where(
            Category.slug == category
        )

    rows = db.execute(stmt.order_by(Model.id).limit(limit)).scalars().all()

    return {
        "count": len(rows),
        "query": q or None,
        "category": category,
        "models": [
            {
                "id": model.id,
                "slug": model.slug,
                "title": model.title,
                "description": model.description,
                "category": model.category.slug if model.category else None,
                "author": model.author.display_name if model.author else None,
                "license": (
                    {
                        "name": model.license.name,
                        "commercial_use": model.license.commercial_use,
                        "modification_allowed": model.license.modification_allowed,
                        "attribution_required": model.license.attribution_required,
                    }
                    if model.license
                    else None
                ),
                "thumbnail": model.thumbnail,
                "preview_file": model.preview_file,
            }
            for model in rows
        ],
    }
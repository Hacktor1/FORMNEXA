"""Model listing and detail endpoints (PHASE 1).

Supports the minimal search/filter surface needed by the frontend:
free-text search over slug/title/description and filtering by category
slug.  Listing is paginated with ``limit``/``offset`` and returns the
total number of matches.  The detail endpoint exposes public metadata and
model file references (without internal storage paths).
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Category, Model
from app.db.session import get_db

models_router = APIRouter(prefix="/models", tags=["models"])

PREVIEW_3D_FORMATS = ("glb", "gltf")
PUBLIC_VISIBILITY = "public"


def _serialize_model(model: Model, include_files: bool = False) -> dict:
    data = {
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
                "source_url": model.license.source_url,
            }
            if model.license
            else None
        ),
        "thumbnail": model.thumbnail,
        "preview_file": model.preview_file,
    }

    if include_files:
        files = sorted(model.model_files, key=lambda file: file.id)
        three_d_file = next(
            (file for file in files if file.format in PREVIEW_3D_FORMATS), None
        )
        data["files"] = [
            {
                "id": file.id,
                "filename": file.filename,
                "format": file.format,
                "size": file.size,
                "created_at": file.created_at.isoformat() if file.created_at else None,
            }
            for file in files
        ]
        # The public URL is intentionally null until a safe file-serving
        # route exists.  Do not invent storage paths or download URLs.
        data["preview3d"] = {
            "supported_formats": list(PREVIEW_3D_FORMATS),
            "format": three_d_file.format if three_d_file else None,
            "url": None,
        }
        data["created_at"] = (
            model.created_at.isoformat() if model.created_at else None
        )
        data["updated_at"] = (
            model.updated_at.isoformat() if model.updated_at else None
        )
        data["visibility"] = model.visibility

    return data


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
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Return one page of public models plus the total number of matches."""
    stmt = select(Model).where(Model.visibility == PUBLIC_VISIBILITY)
    if category:
        stmt = stmt.join(Category, Model.category_id == Category.id).where(
            Category.slug == category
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

    total = (
        db.execute(select(func.count()).select_from(stmt.order_by(None).subquery()))
        .scalar_one()
    )

    rows = (
        db.execute(
            stmt.options(
                selectinload(Model.category),
                selectinload(Model.author),
                selectinload(Model.license),
            )
            .order_by(Model.id)
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .all()
    )

    return {
        "count": len(rows),
        "total": total,
        "limit": limit,
        "offset": offset,
        "query": q or None,
        "category": category,
        "models": [_serialize_model(model) for model in rows],
    }


@models_router.get("/{slug}")
def get_model(slug: str, db: Session = Depends(get_db)):
    """Return a single public model by slug, including file metadata.

Private models are indistinguishable from missing models: the visibility
filter is part of the query so the response is always a 404.
"""
    model = db.execute(
        select(Model)
        .options(
            selectinload(Model.category),
            selectinload(Model.author),
            selectinload(Model.license),
            selectinload(Model.model_files),
        )
        .where(Model.slug == slug, Model.visibility == PUBLIC_VISIBILITY)
    ).scalar_one_or_none()

    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")

    return _serialize_model(model, include_files=True)
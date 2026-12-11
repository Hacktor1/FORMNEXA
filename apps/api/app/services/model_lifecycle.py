"""Model ownership, lifecycle and public-discovery service (PHASE 1.8A).

The authenticated user is the only source of ownership.  Every owner query
includes ``owner_user_id`` in the SQL predicate, so a foreign slug is
indistinguishable from a missing one.  Public queries require the explicit
published state and the public/unlisted visibility predicate.
"""
from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.ids import next_id
from app.core.slugs import unique_slug
from app.db.models import Category, License, Model, ModelFile, User
from app.schemas.content import LicenseSummary, Visibility
from app.schemas.models import (
    ModelCreateRequest,
    ModelDetail,
    ModelFileSummary,
    ModelPublishRequest,
    ModelSummary,
    OwnerModelDetail,
    PublicModelFile,
)
from app.services.auth import utcnow
from app.services.content import ContentConflict, ContentValidation, _resolve_catalog, get_creator_for_user

PREVIEW_3D_FORMATS = ("glb", "gltf")
PUBLISHED_PUBLIC = ("public", "unlisted")


def model_summary(model: Model) -> ModelSummary:
    return ModelSummary(
        id=model.id,
        slug=model.slug,
        title=model.title,
        description=model.description,
        category=model.category.slug if model.category else None,
        author=model.author.display_name if model.author else None,
        author_slug=model.author.slug if model.author else None,
        license=(
            LicenseSummary(
                name=model.license.name,
                commercial_use=model.license.commercial_use,
                modification_allowed=model.license.modification_allowed,
                attribution_required=model.license.attribution_required,
                source_url=model.license.source_url,
            )
            if model.license
            else None
        ),
        status=model.status,
        visibility=model.visibility,
        thumbnail=model.thumbnail,
        preview_file=model.preview_file,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _preview(model: Model) -> tuple[ModelFile | None]:
    files = list(model.model_files)
    current_primary = next(
        (
            file
            for file in files
            if file.purpose == "primary"
            and file.is_current
            and file.format in PREVIEW_3D_FORMATS
        ),
        None,
    )
    if current_primary is not None:
        return current_primary,
    fallback = next(
        (file for file in files if file.format in PREVIEW_3D_FORMATS), None
    )
    return fallback,


def model_file_summaries(model: Model) -> list[ModelFileSummary]:
    return [
        ModelFileSummary(
            id=file.id,
            filename=file.filename,
            format=file.format,
            mime_type=file.mime_type,
            size=file.size,
            purpose=file.purpose,
            is_current=file.is_current,
            superseded_at=file.superseded_at,
            created_at=file.created_at,
        )
        for file in sorted(model.model_files, key=lambda item: item.id)
    ]


def public_model_files(model: Model) -> list[PublicModelFile]:
    return [
        PublicModelFile(
            id=file.id,
            filename=file.filename,
            format=file.format,
            size=file.size,
            created_at=file.created_at,
        )
        for file in sorted(model.model_files, key=lambda item: item.id)
    ]


def public_preview3d(model: Model) -> dict:
    file = _preview(model)[0]
    return {
        "supported_formats": list(PREVIEW_3D_FORMATS),
        "format": file.format if file else None,
        "url": None,
    }


def owner_model_detail(model: Model) -> OwnerModelDetail:
    summary = model_summary(model)
    preview = _preview(model)[0]
    return OwnerModelDetail(
        **summary.model_dump(),
        files=model_file_summaries(model),
        preview3d={
            "supported_formats": list(PREVIEW_3D_FORMATS),
            "format": preview.format if preview else None,
            "url": None,
        },
    )


def _owned_statement(slug: str | None = None, user_id: int | None = None):
    statement = select(Model)
    if slug is not None:
        statement = statement.where(Model.slug == slug)
    if user_id is not None:
        statement = statement.where(Model.owner_user_id == user_id)
    return statement.options(
        selectinload(Model.category),
        selectinload(Model.author),
        selectinload(Model.license),
        selectinload(Model.model_files),
    )


def get_owned_model(db: Session, slug: str, user_id: int) -> Model | None:
    """Ownership is part of the query; missing/foreign rows are identical."""
    return db.scalar(_owned_statement(slug=slug, user_id=user_id))


def create_model(
    db: Session, user: User, payload: ModelCreateRequest
) -> Model:
    creator = get_creator_for_user(db, user.id)
    if creator is None:
        raise ContentConflict(
            "Create a creator profile before creating a model"
        )
    category, license = _resolve_catalog(db, payload.category_id, payload.license_id)
    slug = payload.slug or unique_slug(db, payload.title, Model, fallback="model")
    model = Model(
        id=next_id(db, "models"),
        slug=slug,
        title=payload.title,
        description=payload.description,
        category_id=category.id if category is not None else None,
        author_id=creator.id,
        license_id=license.id if license is not None else None,
        owner_user_id=user.id,
        status="draft",
        visibility="private",
        created_at=utcnow(),
        updated_at=utcnow(),
    )
    db.add(model)
    try:
        db.flush()
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ContentConflict("That public model slug is already taken") from exc
    return model


def list_owned_models(
    db: Session,
    *,
    user_id: int,
    limit: int = 20,
    offset: int = 0,
    status: str | None = None,
    visibility: Visibility | None = None,
    query: str | None = None,
    category: str | None = None,
) -> tuple[list[Model], int]:
    base = select(Model).where(Model.owner_user_id == user_id)
    conditions: list[object] = [Model.owner_user_id == user_id]
    if status is not None:
        base = base.where(Model.status == status)
        conditions.append(Model.status == status)
    if visibility is not None:
        base = base.where(Model.visibility == visibility)
        conditions.append(Model.visibility == visibility)
    if query and query.strip():
        like = f"%{query.strip()}%"
        base = base.where(
            or_(
                Model.slug.ilike(like),
                Model.title.ilike(like),
                Model.description.ilike(like),
            )
        )
        conditions.append(
            or_(
                Model.slug.ilike(like),
                Model.title.ilike(like),
                Model.description.ilike(like),
            )
        )
    if category:
        category_id = db.scalar(select(Category.id).where(Category.slug == category))
        if category_id is None:
            return [], 0
        base = base.where(Model.category_id == category_id)
        conditions.append(Model.category_id == category_id)
    rows = list(
        db.scalars(
            base.options(
                selectinload(Model.category),
                selectinload(Model.author),
                selectinload(Model.license),
            )
            .order_by(Model.created_at.desc(), Model.id.desc())
            .offset(offset)
            .limit(limit)
        )
    )
    total = db.scalar(select(func.count()).select_from(Model).where(*conditions)) or 0
    return rows, total


def update_model(
    db: Session, model: Model, payload
) -> Model:
    changes = payload.model_dump(exclude_unset=True)
    if "title" in changes and changes["title"] is not None:
        model.title = changes["title"]
    if "description" in changes:
        model.description = changes["description"]
    if "category_id" in changes:
        category, _ = _resolve_catalog(db, changes["category_id"], None)
        model.category_id = category.id if category is not None else None
        model.category = category
    if "license_id" in changes:
        _, license = _resolve_catalog(db, None, changes["license_id"])
        model.license_id = license.id if license is not None else None
        model.license = license
    model.updated_at = utcnow()
    db.commit()
    return model


def publish_model(
    db: Session, model: Model, visibility: str
) -> Model:
    if model.status == "published":
        raise ContentConflict("Model is already published")
    if not model.title or not model.description:
        raise ContentConflict(
            "Model cannot be published: title and description are required"
        )
    current_primary = next(
        (
            file
            for file in model.model_files
            if file.purpose == "primary"
            and file.is_current
            and file.storage_path
            and (file.size or 0) > 0
            and file.format in PREVIEW_3D_FORMATS
        ),
        None,
    )
    if current_primary is None:
        raise ContentConflict(
            "Model cannot be published: a valid primary model file is required"
        )
    model.status = "published"
    model.visibility = visibility
    model.updated_at = utcnow()
    db.commit()
    return model


def unpublish_model(db: Session, model: Model) -> Model:
    if model.status != "published":
        raise ContentConflict("Model is not published")
    model.status = "draft"
    model.visibility = "private"
    model.updated_at = utcnow()
    db.commit()
    return model


def delete_model(db: Session, model: Model) -> None:
    db.delete(model)
    db.commit()


def list_public_models(
    db: Session,
    *,
    query: str | None = None,
    category: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[Model], int]:
    statement = select(Model).where(
        Model.status == "published",
        Model.visibility == "public",
    )
    if category:
        statement = statement.join(Category, Model.category_id == Category.id).where(
            Category.slug == category
        )
    if query and query.strip():
        like = f"%{query.strip()}%"
        statement = statement.where(
            or_(
                Model.slug.ilike(like),
                Model.title.ilike(like),
                Model.description.ilike(like),
            )
        )
    total = (
        db.execute(
            select(func.count()).select_from(statement.order_by(None).subquery())
        ).scalar_one()
    )
    rows = list(
        db.scalars(
            statement.options(
                selectinload(Model.category),
                selectinload(Model.author),
                selectinload(Model.license),
            )
            .order_by(Model.id)
            .limit(limit)
            .offset(offset)
        )
    )
    return rows, total


def get_public_model(db: Session, slug: str) -> Model | None:
    return db.scalar(
        select(Model)
        .options(
            selectinload(Model.category),
            selectinload(Model.author),
            selectinload(Model.license),
            selectinload(Model.model_files),
        )
        .where(
            Model.slug == slug,
            Model.status == "published",
            Model.visibility.in_(PUBLISHED_PUBLIC),
        )
    )

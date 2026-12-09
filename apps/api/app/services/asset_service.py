"""Project asset persistence and access rules.

Ownership is enforced by the caller passing a project loaded with the current
user as owner; public delivery re-checks the project's current status and
visibility on every request.  File bytes live in storage; this module only
orchestrates validation, quota checks, metadata commits and cleanup.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.ids import next_id
from app.db.models import Project, ProjectAsset
from app.schemas.asset import (
    AssetAdmin,
    AssetPublic,
    AssetUpdateRequest,
)
from app.services.asset_validation import (
    AssetQuotaError,
    AssetStorageError,
    AssetValidationError,
    validate_asset,
)
from app.services.auth import utcnow
from app.services.storage import get_asset_storage


def _is_publicly_accessible(project: Project) -> bool:
    return (
        project.status == "published"
        and project.visibility in {"public", "unlisted"}
    )


def _clean_display_name(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if len(value) > 220 or len(value.encode("utf-8")) > 220:
        raise AssetValidationError("Display name is too long.")
    if "\x00" in value or any(character == "\n" or character == "\r" for character in value):
        raise AssetValidationError("Display name must be a single line.")
    return value


def _clean_description(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if len(value) > 5000:
        raise AssetValidationError("Description is too long.")
    if "\x00" in value or any(
        ord(character) < 32 and character not in "\n\t" for character in value
    ):
        raise AssetValidationError("Description contains unsupported control characters.")
    return value


def admin_asset_response(asset: ProjectAsset, project: Project) -> AssetAdmin:
    preview_url = None
    if asset.format in {"glb", "jpg", "png", "webp"}:
        preview_url = f"/api/projects/me/{project.slug}/assets/{asset.id}/preview"
    return AssetAdmin(
        id=asset.id,
        filename=asset.original_filename,
        display_name=asset.display_name,
        description=asset.description,
        asset_type=asset.asset_type,  # type: ignore[arg-type]
        format=asset.format,  # type: ignore[arg-type]
        mime_type=asset.mime_type,
        size_bytes=asset.size_bytes,
        sha256=asset.sha256,
        sort_order=asset.sort_order,
        created_at=asset.created_at,
        is_public=_is_publicly_accessible(project),
        download_url=f"/api/projects/me/{project.slug}/assets/{asset.id}/download",
        preview_url=preview_url,
        project_slug=project.slug,
    )


def public_asset_response(asset: ProjectAsset) -> AssetPublic:
    project = asset.project
    preview_url = None
    if asset.format in {"glb", "jpg", "png", "webp"}:
        preview_url = f"/api/assets/{asset.id}/preview"
    return AssetPublic(
        id=asset.id,
        filename=asset.original_filename,
        display_name=asset.display_name,
        description=asset.description,
        asset_type=asset.asset_type,  # type: ignore[arg-type]
        format=asset.format,  # type: ignore[arg-type]
        mime_type=asset.mime_type,
        size_bytes=asset.size_bytes,
        sha256=asset.sha256,
        sort_order=asset.sort_order,
        created_at=asset.created_at,
        download_url=f"/api/assets/{asset.id}/download",
        preview_url=preview_url,
        project_slug=project.slug,
    )


def get_owned_project(db: Session, slug: str, user_id: int) -> Project | None:
    return db.scalar(
        select(Project).where(
            Project.slug == slug,
            Project.owner_user_id == user_id,
        )
    )


def list_owned_assets(db: Session, project: Project) -> list[ProjectAsset]:
    return list(
        db.scalars(
            select(ProjectAsset)
            .where(ProjectAsset.project_id == project.id)
            .order_by(ProjectAsset.sort_order, ProjectAsset.id)
        )
    )


def get_owned_asset(
    db: Session, project: Project, asset_id: int
) -> ProjectAsset | None:
    return db.scalar(
        select(ProjectAsset).where(
            ProjectAsset.id == asset_id,
            ProjectAsset.project_id == project.id,
        )
    )


def _quota_used_bytes(db: Session, user_id: int) -> int:
    used = db.scalar(
        select(func.coalesce(func.sum(ProjectAsset.size_bytes), 0))
        .select_from(ProjectAsset)
        .join(Project, ProjectAsset.project_id == Project.id)
        .where(Project.owner_user_id == user_id)
    )
    return int(used or 0)


def create_asset(
    db: Session,
    project: Project,
    *,
    data: bytes,
    filename: str,
    display_name: str | None,
    description: str | None,
    sort_order: int | None,
) -> ProjectAsset:
    """Validate, store and commit one asset.

    The blob is written before the database commit so a failed transaction
    cannot leave a database row pointing at missing bytes; on commit failure
    the blob is removed.  A crash after commit before an explicit cleanup can
    leave an orphan blob, never a live database row.
    """
    if not data:
        raise AssetValidationError("File is empty.")
    if len(data) > settings.asset_max_file_bytes:
        raise AssetValidationError(
            f"File exceeds the maximum size of {settings.asset_max_file_bytes} bytes.",
            status_code=413,
        )

    detection = validate_asset(filename, data)
    display_name = _clean_display_name(display_name)
    description = _clean_description(description)

    if sort_order is None:
        maximum = db.scalar(
            select(func.max(ProjectAsset.sort_order)).where(
                ProjectAsset.project_id == project.id
            )
        )
        sort_order = int(maximum or -1) + 1

    used = _quota_used_bytes(db, project.owner_user_id)
    if used + len(data) > settings.asset_max_account_bytes:
        raise AssetQuotaError(
            "Account storage quota exceeded; delete an asset or raise the quota."
        )

    storage = get_asset_storage()
    extension = Path(filename).suffix.lower()
    try:
        storage_key, stored_size = storage.save(data, extension)
    except Exception as exc:
        raise AssetStorageError("Could not store the uploaded file.") from exc
    if stored_size != len(data):
        storage.delete(storage_key)
        raise AssetStorageError("Stored file size did not match the upload.")

    asset = ProjectAsset(
        id=next_id(db, "project_assets"),
        project_id=project.id,
        original_filename=filename,
        storage_key=storage_key,
        asset_type=detection.asset_type,
        format=detection.format,
        mime_type=detection.mime_type,
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        display_name=display_name,
        description=description,
        sort_order=sort_order,
    )
    db.add(asset)
    try:
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(storage_key)
        raise
    return asset


def update_asset(
    db: Session, asset: ProjectAsset, payload: AssetUpdateRequest
) -> ProjectAsset:
    changes = payload.model_dump(exclude_unset=True)
    if "display_name" in changes:
        asset.display_name = _clean_display_name(changes["display_name"])
    if "description" in changes:
        asset.description = _clean_description(changes["description"])
    if changes.get("sort_order") is not None:
        asset.sort_order = int(changes["sort_order"])
    asset.updated_at = utcnow()
    db.commit()
    return asset


def delete_asset(db: Session, asset: ProjectAsset) -> None:
    storage_key = asset.storage_key
    try:
        db.delete(asset)
        db.commit()
    except Exception:
        db.rollback()
        raise
    # Remove the blob after commit.  If deletion fails, an orphan remains but
    # is invisible; it is never served through an asset ID.
    try:
        get_asset_storage().delete(storage_key)
    except Exception:
        pass


def get_public_asset(db: Session, asset_id: int) -> ProjectAsset | None:
    asset = db.scalar(
        select(ProjectAsset)
        .where(ProjectAsset.id == asset_id)
        .options(joinedload(ProjectAsset.project))
    )
    if asset is None or not _is_publicly_accessible(asset.project):
        return None
    return asset


def get_public_project_assets(
    db: Session, slug: str
) -> tuple[Project, list[ProjectAsset]] | None:
    project = db.scalar(
        select(Project).where(
            Project.slug == slug,
            Project.status == "published",
            Project.visibility.in_(("public", "unlisted")),
        )
    )
    if project is None:
        return None
    assets = list_owned_assets(db, project)
    return project, assets
"""Project asset persistence and access rules.

Ownership is enforced by the caller passing a project loaded with the current
user as owner; public delivery re-checks the project's current status and
visibility on every request.  File bytes live in storage; this module only
orchestrates validation, quota checks, metadata commits and cleanup.
"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import UploadFile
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
    safe_original_filename,
    validate_asset_stream,
)
from app.services.auth import utcnow
from app.services.quota import acquire_storage_quota_lock, used_storage_bytes
from app.services.scan_service import PENDING, QUARANTINE, scan_now
from app.services.storage import (
    StorageLimitExceeded,
    StoredFile,
    get_asset_storage,
)

logger = logging.getLogger(__name__)

CLEAN_SCAN = "clean"
APPROVED_STORAGE = "approved"


def _is_publicly_accessible(project: Project) -> bool:
    return (
        project.status == "published"
        and project.visibility in {"public", "unlisted"}
    )


def asset_is_publicly_safe(asset: ProjectAsset) -> bool:
    """A public asset must be clean and physically in approved storage."""
    return (
        asset.scan_state == CLEAN_SCAN
        and asset.storage_root == APPROVED_STORAGE
    )


def project_assets_publicly_safe(db: Session, project: Project) -> bool:
    """Every asset of a project must have a completed clean scan.

    Legacy rows are ``pending`` after migration and therefore fail this check;
    they are re-scanned before the project can be served publicly.
    """
    assets = list_owned_assets(db, project)
    return all(asset_is_publicly_safe(asset) for asset in assets)


def project_has_all_clean_assets(db: Session, project_id: int) -> bool:
    """SQL counterpart used by public list/detail queries (no ORM loading)."""
    from sqlalchemy import exists, not_

    return db.scalar(
        select(
            not_(
                exists().where(
                    ProjectAsset.project_id == project_id,
                    ~(
                        (ProjectAsset.scan_state == CLEAN_SCAN)
                        & (ProjectAsset.storage_root == APPROVED_STORAGE)
                    ),
                )
            )
        )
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
    from app.services.content import matches_release_asset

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
        scan_state=asset.scan_state,
        archived=asset.archived,
        can_archive=any(matches_release_asset(asset, item) for row in project.releases
                        for item in row.snapshot["files"]),
        is_public=not asset.archived and _is_publicly_accessible(project),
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


def _remove_blob(
    storage, key: str | None, *, context: str, quarantine: bool = False
) -> None:
    if not key:
        return
    try:
        storage.delete(key, quarantine=quarantine)
    except Exception:  # pragma: no cover - depends on backend failure
        # An orphan blob is invisible; log it for reconciliation rather than
        # turning a cleanup failure into a confusing 500.
        logger.exception(
            "Failed to remove asset blob %s during %s; orphan cleanup required",
            key,
            context,
        )


def create_asset(
    db: Session,
    project: Project,
    *,
    upload: UploadFile,
    studio_project_id: int | None = None,
    filename: str,
    display_name: str | None,
    description: str | None,
    sort_order: int | None,
) -> ProjectAsset:
    """Validate, store and commit one asset from a streamed upload.

    The file is copied to storage in bounded chunks while the per-user quota
    lock is held.  The quota is re-checked with the *actual stored size* after
    the copy and before commit, and the lock remains held through the database
    commit.  Any failure rolls the transaction back and removes the blob, so a
    rejected upload cannot leave a row or an orphaned file behind.
    """
    filename = safe_original_filename(filename)
    display_name = _clean_display_name(display_name)
    description = _clean_description(description)

    storage = get_asset_storage()
    stored: StoredFile | None = None
    stored_quarantine = True
    try:
        # Lock first: concurrent uploads for one account queue here, and the
        # quota check below cannot interleave with another commit.
        acquire_storage_quota_lock(db, project.owner_user_id)
        if studio_project_id is not None:
            current = db.scalar(select(Project.id).where(
                Project.id == studio_project_id, Project.id == project.id,
                Project.owner_user_id == project.owner_user_id, Project.status == "draft"
            ).with_for_update())
            if current is None or not filename.lower().endswith(".stl"):
                raise AssetValidationError("Studio requires a draft project and STL", 409)


        try:
            try:
                stored = storage.save_stream(
                    upload.file,
                    ".pcb" if filename.lower().endswith((".kicad_pcb", ".kicad_mod", ".kicad_sch")) else Path(filename).suffix.lower(),
                    settings.asset_max_file_bytes,
                    quarantine=True,
                )
            except StorageLimitExceeded as exc:
                raise AssetValidationError(
                    f"File exceeds the maximum size of "
                    f"{settings.asset_max_file_bytes} bytes.",
                    status_code=413,
                ) from exc

            if stored.size == 0:
                _remove_blob(storage, stored.key, context="empty asset upload")
                raise AssetValidationError("File is empty.")

            stream = storage.open(stored.key, quarantine=True)
            try:
                detection = validate_asset_stream(filename, stream)
            finally:
                stream.close()

            # Recheck inside the lock with the actual size, not the declared
            # upload size.  Model files share the same account quota.
            used = used_storage_bytes(db, project.owner_user_id)
            if used + stored.size > settings.asset_max_account_bytes:
                raise AssetQuotaError(
                    "Account storage quota exceeded; delete an asset or "
                    "raise the quota."
                )

            if sort_order is None:
                maximum = db.scalar(
                    select(func.max(ProjectAsset.sort_order)).where(
                        ProjectAsset.project_id == project.id
                    )
                )
                sort_order = int(maximum or -1) + 1

            asset = ProjectAsset(
                id=next_id(db, "project_assets"),
                project_id=project.id,
                original_filename=filename,
                storage_key=stored.key,
                asset_type=detection.asset_type,
                format=detection.format,
                mime_type=detection.mime_type,
                size_bytes=stored.size,
                sha256=stored.sha256,
                display_name=display_name,
                description=description,
                sort_order=sort_order,
                storage_root=QUARANTINE,
                scan_state=PENDING,
            )
            db.add(asset)
            db.flush()
            if settings.scan_mode == "sync":
                asset = scan_now(db, asset)
                if asset.scan_state != "clean":
                    db.delete(asset)
                    db.commit()
                    _remove_blob(
                        storage,
                        stored.key,
                        context="sync asset scan not clean",
                        quarantine=True,
                    )
                    raise AssetValidationError(
                        "File did not pass the security scan.",
                        422,
                    )
                stored_quarantine = False
            db.commit()
        except AssetValidationError:
            db.rollback()
            if stored is not None:
                _remove_blob(
                    storage,
                    stored.key,
                    context="asset validation",
                    quarantine=stored_quarantine,
                )
            raise
        except AssetQuotaError:
            db.rollback()
            if stored is not None:
                _remove_blob(
                    storage,
                    stored.key,
                    context="quota",
                    quarantine=stored_quarantine,
                )
            raise
        except Exception:
            db.rollback()
            if stored is not None:
                _remove_blob(
                    storage,
                    stored.key,
                    context="commit",
                    quarantine=stored_quarantine,
                )
            raise
        return asset
    finally:
        # Never leave an uploaded multipart file open after the request is
        # handled; the route also closes it, but this is the service boundary.
        try:
            upload.file.close()
        except Exception:
            pass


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
    quarantine = asset.storage_root == "quarantine"
    try:
        db.delete(asset)
        db.commit()
    except Exception:
        db.rollback()
        raise
    # Remove the blob from the root that actually holds it.  If deletion
    # fails, an orphan remains but is invisible; it is never served through
    # an asset ID.
    try:
        get_asset_storage().delete(storage_key, quarantine=quarantine)
    except Exception:
        logger.error("Project asset cleanup failed after commit. Run storage reconciliation.")


def get_public_asset(db: Session, asset_id: int) -> ProjectAsset | None:
    asset = db.scalar(
        select(ProjectAsset)
        .where(ProjectAsset.id == asset_id)
        .options(joinedload(ProjectAsset.project))
    )
    if (
        asset is None
        or asset.archived
        or not _is_publicly_accessible(asset.project)
        or not asset_is_publicly_safe(asset)
        or not project_has_all_clean_assets(db, asset.project_id)
    ):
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
    if project is None or not project_has_all_clean_assets(db, project.id):
        return None
    assets = [
        asset
        for asset in list_owned_assets(db, project)
        if not asset.archived and asset_is_publicly_safe(asset)
    ]
    return project, assets
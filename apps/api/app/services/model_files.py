"""Owner-scoped model file upload, validation, quota and delivery (PHASE 1.8B).

Model bytes live in the same abstraction as project assets (local filesystem
today, S3-compatible later).  The database stores only an opaque storage key,
SHA-256 checksum and public metadata.  All owner operations include the owner
in the SQL predicate; foreign/missing rows collapse to 404.
"""
from __future__ import annotations

import hashlib
import logging
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import quote

from fastapi import HTTPException, UploadFile
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.ids import next_id
from app.db.models import Model, ModelFile, ModelFile as ModelFileRow
from app.services.asset_validation import (
    AssetQuotaError,
    AssetStorageError,
    AssetValidationError,
    safe_model_filename,
    validate_model_file,
)
from app.services.quota import acquire_storage_quota_lock, used_storage_bytes
from app.services.scan_service import PENDING, QUARANTINE, scan_now
from app.services.storage import StorageLimitExceeded, get_asset_storage

logger = logging.getLogger(__name__)

ModelPurpose = Literal["primary", "source", "preview"]
_PURPOSES = frozenset({"primary", "source", "preview"})
_PREVIEW_FORMATS = frozenset({"glb", "gltf"})
_MEDIA_TYPES = {
    "glb": "model/gltf-binary",
    "stl": "model/stl",
    "3mf": "model/3mf",
}

class ModelFileConflict(Exception):
    """A concurrent primary-file swap could not be serialized."""

    status_code = 409

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _lock_model_row(db: Session, model_id: int) -> None:
    db.execute(
        select(Model.id).where(Model.id == model_id).with_for_update()
    ).scalar_one_or_none()


def _remove_blob(
    storage,
    key: str | None,
    *,
    context: str,
    quarantine: bool = False,
) -> None:
    if not key:
        return
    try:
        storage.delete(key, quarantine=quarantine)
    except Exception:  # pragma: no cover - depends on backend failure
        logger.exception(
            "Failed to remove model blob %s during %s; orphan cleanup required",
            key,
            context,
        )


def _read_blob(storage, key: str) -> bytes:
    stream = storage.open(key, quarantine=True)
    try:
        return stream.read()
    finally:
        stream.close()


def upload_model_file(
    db: Session,
    model: Model,
    upload: UploadFile,
    purpose: ModelPurpose,
) -> ModelFile:
    """Validate, persist and attach one owner-uploaded model file.

    The upload is copied to a random storage key in bounded chunks.  The size
    limit is enforced while reading, not from ``Content-Length``.  The account
    quota is checked under a per-user lock, and the blob is removed whenever
    the database transaction does not commit.
    """
    if purpose not in _PURPOSES:
        raise AssetValidationError("Invalid file purpose.", 422)

    filename = _safe_upload_filename(upload)
    extension = Path(filename).suffix.lower()
    declared_size = getattr(upload, "size", None)

    if declared_size is not None:
        if declared_size > settings.model_max_file_bytes:
            raise AssetValidationError(
                f"File exceeds the maximum size of "
                f"{settings.model_max_file_bytes} bytes.",
                413,
            )
        if (
            declared_size
            + used_storage_bytes(db, model.owner_user_id)
            > settings.asset_max_account_bytes
        ):
            raise AssetQuotaError("Storage quota exceeded.")

    storage = get_asset_storage()
    acquire_storage_quota_lock(db, model.owner_user_id)
    stored_quarantine = True
    try:
        if declared_size is not None:
            used = used_storage_bytes(db, model.owner_user_id)
            if used + declared_size > settings.asset_max_account_bytes:
                raise AssetQuotaError("Storage quota exceeded.")

        try:
            stored = storage.save_stream(
                upload.file,
                extension,
                settings.model_max_file_bytes,
                quarantine=True,
            )
        except StorageLimitExceeded as exc:
            raise AssetValidationError(
                f"File exceeds the maximum size of "
                f"{settings.model_max_file_bytes} bytes.",
                413,
            ) from exc

        if stored.size == 0:
            _remove_blob(storage, stored.key, context="empty model upload", quarantine=stored_quarantine)
            raise AssetValidationError("File is empty.")

        try:
            data = _read_blob(storage, stored.key)
        except Exception:
            _remove_blob(storage, stored.key, context="blob read", quarantine=stored_quarantine)
            raise
        if len(data) != stored.size or hashlib.sha256(data).hexdigest() != stored.sha256:
            _remove_blob(storage, stored.key, context="blob verification", quarantine=stored_quarantine)
            raise AssetStorageError("Stored model file failed verification.")

        try:
            detection = validate_model_file(filename, data)
        except Exception:
            _remove_blob(storage, stored.key, context="model validation", quarantine=stored_quarantine)
            raise

        if purpose == "preview" and detection.format not in _PREVIEW_FORMATS:
            _remove_blob(storage, stored.key, context="preview validation", quarantine=stored_quarantine)
            raise AssetValidationError(
                "Preview files must be GLB.",
                422,
            )

        used = used_storage_bytes(db, model.owner_user_id)
        if used + stored.size > settings.asset_max_account_bytes:
            _remove_blob(storage, stored.key, context="quota check", quarantine=stored_quarantine)
            raise AssetQuotaError("Storage quota exceeded.")

        try:
            _lock_model_row(db, model.id)
            if purpose == "primary":
                db.execute(
                    update(ModelFileRow)
                    .where(
                        ModelFileRow.model_id == model.id,
                        ModelFileRow.purpose == "primary",
                        ModelFileRow.is_current.is_(True),
                    )
                    .values(
                        is_current=False,
                        superseded_at=_utcnow(),
                    )
                )

            model_file = ModelFile(
                id=next_id(db, "model_files"),
                model_id=model.id,
                filename=filename,
                format=detection.format,
                size=stored.size,
                storage_key=stored.key,
                checksum=stored.sha256,
                mime_type=detection.mime_type,
                purpose=purpose,
                is_current=purpose == "primary",
                superseded_at=None if purpose == "primary" else _utcnow(),
                created_at=_utcnow(),
                storage_root=QUARANTINE,
                scan_state=PENDING,
            )
            # The expression above is intentionally explicit; keep the
            # semantics obvious: only swapped primaries carry superseded_at.
            model_file.superseded_at = (
                None if purpose == "primary" else _utcnow()
            )
            db.add(model_file)
            db.flush()
            if settings.scan_mode == "sync":
                model_file = scan_now(db, model_file)
                if model_file.scan_state != "clean":
                    db.delete(model_file)
                    db.commit()
                    _remove_blob(
                        storage,
                        stored.key,
                        context="sync model scan not clean",
                        quarantine=True,
                    )
                    raise AssetValidationError(
                        "File did not pass the security scan.",
                        422,
                    )
                stored_quarantine = False
            db.commit()
            # The route reloads the owner after commit; expire the identity map
            # entry so its model_files collection is re-read instead of reused
            # from before this upload.
            db.expire(model)
        except IntegrityError as exc:
            db.rollback()
            _remove_blob(storage, stored.key, context="primary conflict", quarantine=stored_quarantine)
            raise ModelFileConflict(
                "Concurrent primary file change; retry the upload."
            ) from exc
        except Exception:
            db.rollback()
            _remove_blob(storage, stored.key, context="model upload commit", quarantine=stored_quarantine)
            raise
        return model_file
    except Exception:
        # The lock transaction is released by rollback/commit; any blob that
        # was written but not committed is removed above.  Re-raise so the
        # route maps the exception to the correct HTTP status.
        raise


def _safe_upload_filename(upload: UploadFile) -> str:
    from app.services.asset_validation import safe_model_filename

    filename = safe_model_filename(upload.filename or "")
    if not filename:
        raise AssetValidationError("A valid filename is required.")
    return filename


def _get_owned_file(db: Session, model: Model, file_id: int) -> ModelFile:
    file = db.scalar(
        select(ModelFile).where(
            ModelFile.id == file_id,
            ModelFile.model_id == model.id,
        )
    )
    if file is None:
        raise HTTPException(status_code=404, detail="Model file not found")
    return file


def delete_model_file(db: Session, model: Model, file_id: int) -> None:
    """Delete a file row first, then its blob, and unpublish if that was the
    last current primary.  Blob cleanup failure is logged and surfaced as a
    500 because the DB record is already gone and the orphan needs attention.
    """
    file = _get_owned_file(db, model, file_id)
    storage_key = file.storage_key
    quarantine = file.storage_root == "quarantine"
    was_current_primary = (
        file.purpose == "primary" and file.is_current
    )

    _lock_model_row(db, model.id)
    db.delete(file)
    if was_current_primary:
        still_current = db.scalar(
            select(ModelFile.id)
            .where(
                ModelFile.model_id == model.id,
                ModelFileRow.purpose == "primary",
                ModelFileRow.is_current.is_(True),
            )
            .limit(1)
        )
        if still_current is None:
            model.status = "draft"
            model.visibility = "private"
    db.commit()

    storage = get_asset_storage()
    if storage_key:
        try:
            storage.delete(storage_key, quarantine=quarantine)
        except Exception:
            logger.exception(
                "Failed to delete model blob %s after DB row deletion", storage_key
            )
            raise HTTPException(
                status_code=500,
                detail=(
                    "File record deleted, but storage cleanup failed. "
                    "Contact support with the file id."
                ),
            )


def open_model_file(
    db: Session,
    model: Model,
    file_id: int,
    *,
    preview: bool,
    public: bool = False,
) -> tuple[ModelFile, object]:
    """Return a file row and an open read stream for owner/public delivery.

    Owner downloads are allowed for every owned file so the UI can show and
    delete blocked items.  Preview and every public delivery are fail-closed:
    the row must be clean and physically in approved storage.
    """
    file = _get_owned_file(db, model, file_id)
    if preview and file.format not in _PREVIEW_FORMATS:
        raise HTTPException(
            status_code=404,
            detail="Preview is not available for this file format.",
        )
    if public or preview:
        if (
            file.scan_state != "clean"
            or file.storage_root != "approved"
            or not file.storage_key
        ):
            raise HTTPException(
                status_code=404,
                detail="Model file is not available",
            )
    elif file.scan_state == "infected":
        # Infected content is never downloadable, not even by its owner.
        raise HTTPException(status_code=404, detail="Model file is not available")
    if not file.storage_key:
        raise HTTPException(status_code=404, detail="Model file not found")
    storage = get_asset_storage()
    try:
        stream = storage.open(
            file.storage_key, quarantine=file.storage_root == "quarantine"
        )
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail="Model file not found") from exc
    return file, stream


def _media_type(file: ModelFile) -> str:
    return file.mime_type or _MEDIA_TYPES.get(file.format, "application/octet-stream")


def _content_disposition(disposition: str, filename: str) -> str:
    ascii_name = filename.encode("ascii", "ignore").decode("ascii") or "download"
    ascii_name = ascii_name.replace('"', "_").replace("\\", "_")
    return (
        f'{disposition}; filename="{ascii_name}"; '
        f"filename*=UTF-8''{quote(filename, safe='')}"
    )


def _iter_stream(stream: object) -> Iterator[bytes]:
    try:
        while True:
            chunk = stream.read(1024 * 1024)  # type: ignore[attr-defined]
            if not chunk:
                break
            yield chunk
    finally:
        stream.close()  # type: ignore[attr-defined]


def file_response(
    file: ModelFile,
    stream: object,
    *,
    inline: bool,
):
    from fastapi.responses import StreamingResponse

    headers = {
        "Content-Type": _media_type(file),
        "Content-Disposition": _content_disposition(
            "inline" if inline else "attachment",
            file.filename,
        ),
        "Content-Length": str(file.size),
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "private, max-age=0, no-store",
    }
    return StreamingResponse(
        _iter_stream(stream),
        media_type=_media_type(file),
        headers=headers,
    )
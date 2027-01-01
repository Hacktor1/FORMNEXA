"""DTO builders for model metadata and safe public download URLs.

The builders never expose storage keys, filesystem paths or checksums.  They
also return ``None`` for a URL when the row is a legacy PHASE 1.8A row without
an opaque storage key, so such a row cannot be advertised as downloadable.
"""
from __future__ import annotations

from app.db.models import Model, ModelFile
from app.schemas.content import LicenseSummary
from app.schemas.models import (
    ModelDetail,
    ModelFileSummary,
    Model3DPreview,
    ModelSummary,
    OwnerModelDetail,
    PublicModelFile,
)

PREVIEW_3D_FORMATS = ("glb", "gltf")
_PUBLIC_FILE_BASE = "/api/models/{slug}/files/{file_id}"
_OWNER_FILE_BASE = "/api/models/me/{slug}/files/{file_id}"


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


def _preview(model: Model) -> ModelFile | None:
    files = list(model.model_files)
    current_primary = next(
        (
            file
            for file in files
            if file.purpose == "primary"
            and file.is_current
            and file.format in PREVIEW_3D_FORMATS
            and file.scan_state == "clean"
            and file.storage_root == "approved"
        ),
        None,
    )
    if current_primary is not None:
        return current_primary
    return next(
        (
            file
            for file in files
            if file.format in PREVIEW_3D_FORMATS
            and file.scan_state == "clean"
            and file.storage_root == "approved"
        ),
        None,
    )


def _file_url(
    model: Model,
    file: ModelFile,
    *,
    owner: bool,
    preview: bool,
) -> str | None:
    if not file.storage_key:
        return None
    if preview and file.format not in PREVIEW_3D_FORMATS:
        return None
    base = _OWNER_FILE_BASE if owner else _PUBLIC_FILE_BASE
    return base.format(slug=model.slug, file_id=file.id) + (
        "/preview" if preview else "/download"
    )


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
            scan_state=file.scan_state,
            download_url=_file_url(
                model, file, owner=True, preview=False
            ),
            preview_url=_file_url(
                model, file, owner=True, preview=True
            )
            if file.scan_state == "clean" and file.storage_root == "approved"
            else None,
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
            download_url=_file_url(
                model, file, owner=False, preview=False
            ),
            preview_url=_file_url(
                model, file, owner=False, preview=True
            ),
        )
        for file in sorted(model.model_files, key=lambda item: item.id)
        if file.scan_state == "clean"
        and file.storage_root == "approved"
        and file.storage_key
    ]


def owner_model_detail(model: Model) -> OwnerModelDetail:
    summary = model_summary(model)
    preview = _preview(model)
    return OwnerModelDetail(
        **summary.model_dump(),
        files=model_file_summaries(model),
        preview3d=Model3DPreview(
            supported_formats=list(PREVIEW_3D_FORMATS),
            format=preview.format if preview else None,
            url=_file_url(model, preview, owner=True, preview=True)
            if preview
            else None,
        ),
    )


def public_model_detail(model: Model) -> ModelDetail:
    summary = model_summary(model)
    preview = _preview(model)
    return ModelDetail(
        **summary.model_dump(),
        files=public_model_files(model),
        preview3d=Model3DPreview(
            supported_formats=list(PREVIEW_3D_FORMATS),
            format=preview.format if preview else None,
            url=_file_url(model, preview, owner=False, preview=True)
            if preview
            else None,
        ),
    )
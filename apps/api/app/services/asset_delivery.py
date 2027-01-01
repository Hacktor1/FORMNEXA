"""Streaming delivery helpers for project assets.

Responses never expose the storage key or absolute path.  Downloads use
``attachment``; previews use ``inline`` with an explicit, validated MIME type.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from urllib.parse import quote

from fastapi.responses import StreamingResponse

from app.db.models import ProjectAsset
from app.services.storage import get_asset_storage

PREVIEW_FORMATS = {"glb", "jpg", "png", "webp"}


def asset_headers(asset: ProjectAsset, *, inline: bool) -> dict[str, str]:
    disposition = "inline" if inline else "attachment"
    ascii_name = asset.original_filename.encode("ascii", "ignore").decode("ascii")
    if not ascii_name:
        ascii_name = "asset"
    utf8_name = quote(asset.original_filename, safe="")
    return {
        "Content-Disposition": (
            f"{disposition}; filename=\"{ascii_name}\"; "
            f"filename*=UTF-8''{utf8_name}"
        ),
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
        "Cross-Origin-Resource-Policy": "same-origin",
    }


def _iter_file(fileobj) -> Iterator[bytes]:
    try:
        while True:
            chunk = fileobj.read(64 * 1024)
            if not chunk:
                break
            yield chunk
    finally:
        fileobj.close()


def stream_asset(
    asset: ProjectAsset,
    *,
    inline: bool,
    allow_quarantine: bool = False,
) -> StreamingResponse:
    if asset.asset_type in ("firmware", "pcb"):
        from hashlib import file_digest
        from fastapi import HTTPException
        if inline or asset.scan_state != "clean" or asset.storage_root != "approved":
            raise HTTPException(404, "Asset unavailable")
        try:
            source = get_asset_storage().open(asset.storage_key)
        except OSError:
            raise HTTPException(404, "Asset unavailable") from None
        try:
            if file_digest(source, "sha256").hexdigest() != asset.sha256:
                raise HTTPException(404, "Asset unavailable")
            source.seek(0)
            return StreamingResponse(_iter_file(source), media_type="application/octet-stream",
                                     headers=asset_headers(asset, inline=False))
        except Exception:
            source.close()
            raise
    storage = get_asset_storage()
    in_quarantine = asset.storage_root == "quarantine"
    if in_quarantine and not allow_quarantine:
        raise FileNotFoundError(asset.storage_key)
    if not storage.exists(asset.storage_key, quarantine=in_quarantine):
        raise FileNotFoundError(asset.storage_key)
    headers = asset_headers(asset, inline=inline)
    return StreamingResponse(
        _iter_file(
            storage.open(asset.storage_key, quarantine=in_quarantine)
        ),
        media_type=asset.mime_type,
        headers=headers,
    )
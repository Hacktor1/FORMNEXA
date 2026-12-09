"""Public asset delivery routes.

Every request re-checks the linked project's current status and visibility,
so unpublishing or privatising a project immediately removes asset access.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.asset import AssetPublic
from app.services.asset_delivery import PREVIEW_FORMATS, stream_asset
from app.services.asset_service import (
    get_public_asset,
    public_asset_response,
)
from app.services.storage import get_asset_storage

router = APIRouter(prefix="/assets", tags=["assets"])


def _public_asset_or_404(db: Session, asset_id: int):
    asset = get_public_asset(db, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return asset


@router.get("/{asset_id}", response_model=AssetPublic)
def read_public_asset(
    asset_id: int,
    db: Session = Depends(get_db),
):
    asset = _public_asset_or_404(db, asset_id)
    return public_asset_response(asset)


@router.get("/{asset_id}/download")
def download_public_asset(
    asset_id: int,
    db: Session = Depends(get_db),
):
    asset = _public_asset_or_404(db, asset_id)
    if not get_asset_storage().exists(asset.storage_key):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return stream_asset(asset, inline=False)


@router.get("/{asset_id}/preview")
def preview_public_asset(
    asset_id: int,
    db: Session = Depends(get_db),
):
    asset = _public_asset_or_404(db, asset_id)
    if asset.format not in PREVIEW_FORMATS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Preview not available"
        )
    if not get_asset_storage().exists(asset.storage_key):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return stream_asset(asset, inline=True)
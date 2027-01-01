"""Request/response schemas for project assets (PHASE 1.5.2)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AssetType = Literal["3d_model", "image", "pcb", "firmware"]
AssetFormat = Literal["stl", "3mf", "glb", "jpg", "png", "webp", "kicad_pcb", "hex", "kicad_sch", "kicad_mod"]


class AssetBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    filename: str
    display_name: str | None
    description: str | None
    asset_type: AssetType
    format: AssetFormat
    mime_type: str
    size_bytes: int
    sha256: str
    sort_order: int
    created_at: datetime


class AssetAdmin(AssetBase):
    """Owner-only metadata plus non-sensitive, same-origin delivery URLs."""

    archived: bool = False
    can_archive: bool = False
    scan_state: str
    is_public: bool
    download_url: str
    preview_url: str | None
    project_slug: str


class AssetPublic(AssetBase):
    """Public metadata for an asset whose project is currently public."""

    download_url: str
    preview_url: str | None
    project_slug: str


class AssetAdminList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assets: list[AssetAdmin]


class AssetPublicList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assets: list[AssetPublic]


class AssetUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, max_length=220)
    description: str | None = Field(default=None, max_length=5000)
    sort_order: int | None = Field(default=None, ge=0, le=1_000_000)
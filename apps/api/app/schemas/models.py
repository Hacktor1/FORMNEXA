"""Request/response schemas for the model ownership and lifecycle API.

Public DTOs contain only creator-facing fields.  Owner user ids, storage paths
and checksums are deliberately absent from every model response model.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.content import (
    CategorySummary,
    CreatorSummary,
    LicenseSummary,
    Visibility,
)

ModelStatus = Literal["draft", "published"]
PublishVisibility = Literal["public", "unlisted"]

_TRANSLATION = str.maketrans(
    {
        "ł": "l",
        "Ł": "l",
        "đ": "d",
        "Đ": "D",
        "æ": "ae",
        "Æ": "AE",
        "œ": "oe",
        "Œ": "OE",
        "ø": "o",
        "Ø": "O",
        "þ": "th",
        "Þ": "Th",
        "ð": "d",
        "Ð": "D",
    }
)


def _normalise_single_line(value: str) -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValueError("Value must not be empty")
    return cleaned


def _normalise_multiline(value: str | None, *, max_length: int) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > max_length:
        raise ValueError(f"Value must be at most {max_length} characters")
    return cleaned


def _slugify(value: str, max_length: int = 120) -> str:
    normalized = unicodedata.normalize("NFKD", value).translate(_TRANSLATION)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value.lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    if not slug:
        return "item"
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip("-")
    return slug or "item"


def _normalise_slug(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = _slugify(value)
    if not (3 <= len(normalized) <= 120) or not re.fullmatch(
        r"[a-z0-9]+(?:-[a-z0-9]+)*", normalized
    ):
        raise ValueError(
            "Slug must be 3-120 characters and use letters, digits or single hyphens"
        )
    return normalized


class ModelCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=220)
    slug: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=20000)
    category_id: int | None = Field(default=None, ge=1)
    license_id: int | None = Field(default=None, ge=1)

    @field_validator("title")
    @classmethod
    def _normalise_title(cls, value: str) -> str:
        return _normalise_single_line(value)

    @field_validator("slug")
    @classmethod
    def _normalise_slug(cls, value: str | None) -> str | None:
        return _normalise_slug(value)

    @field_validator("description")
    @classmethod
    def _normalise_description(cls, value: str | None) -> str | None:
        return _normalise_multiline(value, max_length=20000)


class ModelUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=220)
    description: str | None = Field(default=None, max_length=20000)
    category_id: int | None = Field(default=None, ge=1)
    license_id: int | None = Field(default=None, ge=1)

    @field_validator("title")
    @classmethod
    def _normalise_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalise_single_line(value)

    @field_validator("description")
    @classmethod
    def _normalise_description(cls, value: str | None) -> str | None:
        return _normalise_multiline(value, max_length=20000)


class ModelPublishRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    visibility: PublishVisibility = "public"


class ModelFileSummary(BaseModel):
    """Owner-side file metadata.  Internal storage/checksum fields are absent."""

    id: int
    filename: str
    format: str
    mime_type: str | None
    size: int
    purpose: str
    is_current: bool
    superseded_at: datetime | None
    created_at: datetime | None
    scan_state: str
    download_url: str | None = None
    preview_url: str | None = None


class PublicModelFile(BaseModel):
    """Public file metadata contract.

    Storage keys, filesystem paths, checksums, MIME types, purposes and current
    flags are intentionally absent.  URLs are safe, public-facing references.
    """

    id: int
    filename: str
    format: str
    size: int
    created_at: datetime | None
    download_url: str | None = None
    preview_url: str | None = None


class ModelSummary(BaseModel):
    id: int
    slug: str
    title: str
    description: str | None
    category: str | None
    author: str | None
    author_slug: str | None
    license: LicenseSummary | None
    status: ModelStatus
    visibility: Visibility
    thumbnail: str | None
    preview_file: str | None
    created_at: datetime | None
    updated_at: datetime | None


class ModelFileListResponse(BaseModel):
    files: list[ModelFileSummary]


class Model3DPreview(BaseModel):
    supported_formats: list[str]
    format: str | None
    url: str | None


class ModelDetail(ModelSummary):
    files: list[PublicModelFile]
    preview3d: Model3DPreview


class OwnerModelDetail(ModelSummary):
    files: list[ModelFileSummary]
    preview3d: Model3DPreview


class ModelListResponse(BaseModel):
    count: int
    total: int
    limit: int
    offset: int
    query: str | None
    category: str | None
    models: list[ModelSummary]


class WorkspaceModelCounts(BaseModel):
    total: int
    drafts: int
    published: int
    private: int
    unlisted: int
    public: int


class WorkspaceModelsResponse(BaseModel):
    counts: WorkspaceModelCounts

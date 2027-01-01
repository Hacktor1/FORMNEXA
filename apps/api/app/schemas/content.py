"""Request/response schemas for creator identities and projects.

Public responses intentionally contain only creator-facing fields.  Account
email, user ids, session ids and CSRF tokens are never part of these models.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

from app.core.slugs import is_valid_slug, slugify

Visibility = Literal["private", "unlisted", "public"]
ProjectStatus = Literal["draft", "published"]
ContentType = Literal["3d_model", "image", "mixed", "none"]
ProjectSort = Literal["created", "updated", "relevance"]


def _single_line(value: str) -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValueError("Value must not be empty")
    return cleaned


def _multiline(value: str, *, max_length: int, allow_empty: bool = False) -> str:
    cleaned = value.strip()
    if not cleaned and not allow_empty:
        raise ValueError("Value must not be empty")
    if len(cleaned) > max_length:
        raise ValueError(f"Value must be at most {max_length} characters")
    return cleaned


class CreatorCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str = Field(min_length=1, max_length=120)
    slug: str | None = Field(default=None, max_length=120)
    biography: str | None = Field(default=None, max_length=5000)
    profile_image_url: HttpUrl | None = None
    website: HttpUrl | None = None

    @field_validator("display_name")
    @classmethod
    def _normalise_display_name(cls, value: str) -> str:
        return _single_line(value)

    @field_validator("slug")
    @classmethod
    def _normalise_slug(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = slugify(value)
        if not is_valid_slug(normalized, min_length=3, max_length=120):
            raise ValueError(
                "Slug must be 3-120 characters and use letters, digits or single hyphens"
            )
        return normalized

    @field_validator("biography")
    @classmethod
    def _normalise_biography(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _multiline(value, max_length=5000, allow_empty=True)

    @model_validator(mode="before")
    @classmethod
    def _blank_urls_to_none(cls, data: object) -> object:
        if isinstance(data, dict):
            for key in ("profile_image_url", "website"):
                if data.get(key) == "":
                    data[key] = None
        return data


class CreatorUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    biography: str | None = Field(default=None, max_length=5000)
    profile_image_url: HttpUrl | None = None
    website: HttpUrl | None = None

    @field_validator("display_name")
    @classmethod
    def _normalise_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _single_line(value)

    @field_validator("biography")
    @classmethod
    def _normalise_biography(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _multiline(value, max_length=5000, allow_empty=True)

    @model_validator(mode="before")
    @classmethod
    def _blank_urls_to_none(cls, data: object) -> object:
        if isinstance(data, dict):
            for key in ("profile_image_url", "website"):
                if data.get(key) == "":
                    data[key] = None
        return data


class CreatorPublic(BaseModel):
    slug: str
    display_name: str
    biography: str | None
    profile_image_url: str | None
    website: str | None
    created_at: datetime | None
    updated_at: datetime | None


class CreatorSummary(BaseModel):
    slug: str
    display_name: str


class ProjectCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=220)
    slug: str | None = Field(default=None, max_length=120)
    summary: str | None = Field(default=None, max_length=500)
    description: str | None = Field(default=None, max_length=20000)
    category_id: int | None = Field(default=None, ge=1)
    license_id: int | None = Field(default=None, ge=1)

    @field_validator("title")
    @classmethod
    def _normalise_title(cls, value: str) -> str:
        return _single_line(value)

    @field_validator("slug")
    @classmethod
    def _normalise_slug(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = slugify(value)
        if not is_valid_slug(normalized, min_length=3, max_length=120):
            raise ValueError(
                "Slug must be 3-120 characters and use letters, digits or single hyphens"
            )
        return normalized

    @field_validator("summary")
    @classmethod
    def _normalise_summary(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _multiline(value, max_length=500, allow_empty=True)

    @field_validator("description")
    @classmethod
    def _normalise_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _multiline(value, max_length=20000, allow_empty=True)


class Component(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    references: str = Field(min_length=1, max_length=240, pattern=r"^[a-zA-Z][a-zA-Z0-9_-]*(, *[a-zA-Z][a-zA-Z0-9_-]*)*$")
    part: str = Field(min_length=1, max_length=100, pattern=r"^[^\x00-\x1f]+$")
    manufacturer: str = Field(default="", max_length=100, pattern=r"^[^\x00-\x1f]*$")
    quantity: int = Field(ge=1, le=10000)
    dnp: bool = False
    description: str = Field(default="", max_length=300, pattern=r"^[^\x00-\x1f]*$")
    specs: str = Field(default="", max_length=300, pattern=r"^[^\x00-\x1f]*$")
    substitute: str = Field(default="", max_length=100, pattern=r"^[^\x00-\x1f]*$")
    lifecycle: Literal["unknown", "active", "nrnd", "obsolete"] = "unknown"
    datasheet: str = Field(default="", max_length=500)

    @field_validator("datasheet")
    @classmethod
    def safe_datasheet(cls, value):
        if value:
            parsed = HttpUrl(value)
            if (parsed.scheme != "https" or parsed.username or parsed.password
                    or not value.startswith("https://") or any(c.isspace() for c in value)):
                raise ValueError("Use a public HTTPS link without credentials")
        return value


class Hardware(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    revision: str = Field(min_length=1, max_length=64, pattern=r"^[^\x00-\x1f]+$")
    pcb: str = Field(default="", max_length=160, pattern=r"^[^\x00-\x1f]*$")
    firmware: str = Field(default="", max_length=160, pattern=r"^[^\x00-\x1f]*$")
    firmware_revision: str = Field(default="", max_length=64, pattern=r"^[^\x00-\x1f]*$")
    target: str = Field(default="", max_length=100, pattern=r"^[^\x00-\x1f]*$")
    documentation: str = Field(default="", max_length=6000, pattern=r"^[^\x00]*$")
    parts: list[Component] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def validate_parts(self):
        seen = set()
        catalog = {}
        for part in self.parts:
            key = (part.manufacturer.casefold(), part.part.casefold())
            record = part.model_dump(exclude={"references", "quantity", "dnp", "part", "manufacturer"})
            if catalog.setdefault(key, record) != record:
                raise ValueError("Conflicting catalog records")
            refs = [ref.strip().upper() for ref in part.references.split(",")]
            if len(refs) != part.quantity or len(set(refs)) != len(refs) or seen.intersection(refs):
                raise ValueError("List each placement once and match quantity")
            part.references = ", ".join(r.strip() for r in part.references.split(","))
            seen.update(refs)
        if self.firmware and not self.target:
            raise ValueError("A firmware entry requires a target")
        return self


class BuildStep(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=100, pattern=r"^[^\x00-\x1f]+$")
    text: str = Field(min_length=1, max_length=1800, pattern=r"^[^\x00]+$")
    tools: str = Field(default="", max_length=240, pattern=r"^[^\x00]*$")
    safety: str = Field(default="", max_length=600, pattern=r"^[^\x00]*$")
    references: str = Field(default="", max_length=240, pattern=r"^[^\x00]*$")
    minutes: int = Field(ge=1, le=1440)


class Guide(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    level: Literal["beginner", "intermediate", "advanced"]
    revision: str = Field(default="", max_length=64, pattern=r"^[^\x00-\x1f]*$")
    steps: list[BuildStep] = Field(min_length=1, max_length=40)


class ProjectUpdateRequest(BaseModel):
    guide: Guide | None = None
    hardware: Hardware | None = None
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=220)
    summary: str | None = Field(default=None, max_length=500)
    description: str | None = Field(default=None, max_length=20000)
    visibility: Visibility | None = None
    category_id: int | None = Field(default=None, ge=1)
    license_id: int | None = Field(default=None, ge=1)

    @field_validator("title")
    @classmethod
    def _normalise_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _single_line(value)

    @field_validator("summary")
    @classmethod
    def _normalise_summary(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _multiline(value, max_length=500, allow_empty=True)

    @field_validator("description")
    @classmethod
    def _normalise_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _multiline(value, max_length=20000, allow_empty=True)


class CategorySummary(BaseModel):
    slug: str
    name: str


class LicenseSummary(BaseModel):
    name: str
    commercial_use: bool | None
    modification_allowed: bool | None
    attribution_required: bool | None
    source_url: str | None

    @model_validator(mode="after")
    def known_terms_only(self):
        terms = {
            "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
            "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
            "CC BY-NC 4.0": "https://creativecommons.org/licenses/by-nc/4.0/",
            "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
        }
        if not self.source_url or terms.get(self.name) != self.source_url:
            self.commercial_use = None
            self.modification_allowed = None
            self.attribution_required = None
        return self


class ProjectSummary(BaseModel):
    id: int
    slug: str
    title: str
    summary: str | None
    status: ProjectStatus
    visibility: Visibility
    creator: CreatorSummary
    category: CategorySummary | None
    license: LicenseSummary | None
    created_at: datetime | None
    updated_at: datetime | None


class Attribution(BaseModel):
    slug: str
    number: int
    title: str
    creator: CreatorSummary
    license: LicenseSummary


class ReleaseFile(BaseModel):
    download_url: str | None = None
    filename: str
    sha256: str
    size: int


class Release(BaseModel):
    guide: Guide | None = None
    hardware: Hardware | None = None
    deprecated: bool = False
    note: str = ""
    restored_from: int | None = None
    number: int
    released_at: datetime
    title: str
    summary: str | None
    description: str | None
    creator: CreatorSummary
    license: LicenseSummary | None
    files: list[ReleaseFile]
    can_fork: bool


class ProjectDetail(ProjectSummary):
    guide: Guide | None = None
    hardware: Hardware | None = None
    lineage: list[Attribution] = Field(default_factory=list)
    releases: list[Release] = Field(default_factory=list)
    description: str | None


class ProjectListResponse(BaseModel):
    count: int
    total: int
    limit: int
    offset: int
    query: str | None
    creator: str | None
    category: str | None
    content_type: ContentType | None
    sort: ProjectSort | None
    projects: list[ProjectSummary]


class CatalogCategory(BaseModel):
    id: int
    slug: str
    name: str
    parent_id: int | None


class CatalogLicense(LicenseSummary):
    id: int


class CatalogResponse(BaseModel):
    categories: list[CatalogCategory]
    licenses: list[CatalogLicense]


class ProjectCategoryOption(BaseModel):
    slug: str
    name: str
    count: int


class ProjectMetaResponse(BaseModel):
    categories: list[ProjectCategoryOption]
    content_types: list[ContentType]


class WorkspaceCounts(BaseModel):
    total: int
    drafts: int
    published: int
    private: int
    unlisted: int
    public: int


class WorkspaceResponse(BaseModel):
    activity: dict[str, int]
    counts: WorkspaceCounts
    recent: list[ProjectSummary]
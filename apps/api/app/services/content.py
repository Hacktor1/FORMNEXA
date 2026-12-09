"""Creator and project persistence, serialization and visibility rules.

Authorization lives in the routers (they derive the user from the validated
session) and in the ownership queries here.  No route accepts a user id or
creator id from the client as proof of ownership.
"""
from __future__ import annotations

from datetime import timezone
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.slugs import unique_slug
from app.core.ids import next_id
from app.db.models import Author, Project, ProjectAsset, User
from app.schemas.content import (
    CreatorCreateRequest,
    CreatorPublic,
    CreatorSummary,
    CreatorUpdateRequest,
    ProjectCreateRequest,
    ProjectDetail,
    ProjectListResponse,
    ProjectSummary,
    ProjectUpdateRequest,
)
from app.services.auth import utcnow
from app.services.storage import get_asset_storage


class ContentConflict(Exception):
    """A state/conflict that maps to HTTP 409 without leaking private data."""

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


def _url_or_none(value: Any) -> str | None:
    return str(value) if value is not None else None


def _utc(value: Any) -> Any:
    """Return a timezone-aware UTC datetime (SQLite drops tz on read)."""
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def creator_public(creator: Author) -> CreatorPublic:
    """Public-only creator response; never includes email or user id."""
    if creator.slug is None:
        raise ContentConflict("Creator profile is missing a public slug")
    return CreatorPublic(
        slug=creator.slug,
        display_name=creator.display_name,
        biography=creator.description,
        profile_image_url=creator.profile_image,
        website=creator.website,
        created_at=_utc(creator.created_at),
        updated_at=_utc(creator.updated_at),
    )


def creator_summary(creator: Author) -> CreatorSummary:
    if creator.slug is None:
        raise ContentConflict("Creator profile is missing a public slug")
    return CreatorSummary(slug=creator.slug, display_name=creator.display_name)


def project_summary(project: Project) -> ProjectSummary:
    if project.creator is None:
        raise ContentConflict("Project is missing its creator profile")
    return ProjectSummary(
        id=project.id,
        slug=project.slug,
        title=project.title,
        summary=project.summary,
        status=project.status,
        visibility=project.visibility,
        creator=creator_summary(project.creator),
        created_at=_utc(project.created_at),
        updated_at=_utc(project.updated_at),
    )


def project_detail(project: Project) -> ProjectDetail:
    base = project_summary(project)
    return ProjectDetail(**base.model_dump(), description=project.description)


def get_creator_for_user(db: Session, user_id: int) -> Author | None:
    return db.scalar(select(Author).where(Author.user_id == user_id))


def get_public_creator(db: Session, slug: str) -> Author | None:
    return db.scalar(
        select(Author).where(Author.slug == slug, Author.slug.is_not(None))
    )


def get_owned_project(db: Session, slug: str, user_id: int) -> Project | None:
    """Ownership is part of the query; a missing/foreign row is indistinguishable."""
    return db.scalar(
        select(Project).where(Project.slug == slug, Project.owner_user_id == user_id)
    )


def get_public_project(db: Session, slug: str) -> Project | None:
    return db.scalar(
        select(Project).where(
            Project.slug == slug,
            Project.status == "published",
            Project.visibility.in_(("public", "unlisted")),
        )
    )


def _apply_creator_update(
    creator: Author, changes: dict[str, Any]
) -> None:
    if "display_name" in changes and changes["display_name"] is not None:
        creator.display_name = changes["display_name"]
    if "biography" in changes:
        creator.description = changes["biography"] or None
    if "profile_image_url" in changes:
        creator.profile_image = _url_or_none(changes["profile_image_url"])
    if "website" in changes:
        creator.website = _url_or_none(changes["website"])
    creator.updated_at = utcnow()


def create_creator(
    db: Session, user: User, payload: CreatorCreateRequest
) -> Author:
    if get_creator_for_user(db, user.id) is not None:
        raise ContentConflict("This account already has a creator profile")
    slug = payload.slug or unique_slug(
        db, payload.display_name, Author, fallback="creator"
    )
    creator = Author(
        id=next_id(db, "authors"),
        display_name=payload.display_name,
        slug=slug,
        user_id=user.id,
        website=_url_or_none(payload.website),
        profile_image=_url_or_none(payload.profile_image_url),
        description=payload.biography or None,
        created_at=utcnow(),
        updated_at=utcnow(),
    )
    db.add(creator)
    try:
        db.flush()
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ContentConflict("That public slug is already taken") from exc
    return creator


def update_creator(
    db: Session, creator: Author, payload: CreatorUpdateRequest
) -> Author:
    _apply_creator_update(creator, payload.model_dump(exclude_unset=True))
    db.commit()
    return creator


def create_project(
    db: Session, user: User, payload: ProjectCreateRequest
) -> Project:
    creator = get_creator_for_user(db, user.id)
    if creator is None:
        raise ContentConflict(
            "Create a creator profile before creating a project"
        )
    slug = payload.slug or unique_slug(db, payload.title, Project, fallback="project")
    project = Project(
        id=next_id(db, "projects"),
        title=payload.title,
        slug=slug,
        summary=payload.summary or None,
        description=payload.description or None,
        owner_user_id=user.id,
        creator_author_id=creator.id,
        status="draft",
        visibility="private",
        created_at=utcnow(),
        updated_at=utcnow(),
    )
    db.add(project)
    try:
        db.flush()
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ContentConflict("That public project slug is already taken") from exc
    return project


def update_project(
    db: Session, project: Project, payload: ProjectUpdateRequest
) -> Project:
    changes = payload.model_dump(exclude_unset=True)
    if "title" in changes and changes["title"] is not None:
        project.title = changes["title"]
    if "summary" in changes:
        project.summary = changes["summary"] or None
    if "description" in changes:
        project.description = changes["description"] or None
    if "visibility" in changes and changes["visibility"] is not None:
        project.visibility = changes["visibility"]
    project.updated_at = utcnow()
    db.commit()
    return project


def publish_project(db: Session, project: Project) -> Project:
    project.status = "published"
    project.updated_at = utcnow()
    db.commit()
    return project


def unpublish_project(db: Session, project: Project) -> Project:
    project.status = "draft"
    project.updated_at = utcnow()
    db.commit()
    return project


def delete_project(db: Session, project: Project) -> None:
    asset_keys = list(
        db.scalars(
            select(ProjectAsset.storage_key).where(ProjectAsset.project_id == project.id)
        )
    )
    try:
        db.delete(project)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ContentConflict(
            "Project has derived projects and cannot be deleted"
        ) from exc
    # The database rows are gone.  Remove blobs after commit; a crash between
    # commit and cleanup leaves an orphan blob, never a dangling database row.
    storage = get_asset_storage()
    for key in asset_keys:
        try:
            storage.delete(key)
        except Exception:
            # Keep the project deletion successful; the orphan is invisible
            # to the API and is swept by an operational job later.
            continue


def _public_project_statement(
    *,
    query: str | None,
    creator_slug: str | None,
):
    statement = select(Project).where(
        Project.status == "published",
        Project.visibility == "public",
    )
    if query or creator_slug:
        statement = statement.join(Project.creator)
    if query:
        pattern = f"%{query}%"
        statement = statement.where(
            or_(
                Project.title.ilike(pattern),
                Project.summary.ilike(pattern),
                Project.description.ilike(pattern),
                Author.display_name.ilike(pattern),
                Author.slug.ilike(pattern),
            )
        )
    if creator_slug:
        statement = statement.where(Author.slug == creator_slug)
    return statement


def list_public_projects(
    db: Session,
    *,
    query: str | None = None,
    creator_slug: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Project], int]:
    statement = _public_project_statement(
        query=query, creator_slug=creator_slug
    ).options(selectinload(Project.creator))
    rows = list(
        db.scalars(
            statement.order_by(Project.created_at.desc(), Project.id.desc())
            .offset(offset)
            .limit(limit)
        )
    )
    count_statement = _public_project_statement(
        query=query, creator_slug=creator_slug
    ).with_only_columns(func.count())
    # ``with_only_columns`` replaces the selected entity; keep the same joins
    # and filters so the total matches the page exactly.
    total = db.scalar(count_statement) or 0
    return rows, total


def list_owned_projects(
    db: Session,
    *,
    user_id: int,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Project], int]:
    base = select(Project).where(Project.owner_user_id == user_id)
    rows = list(
        db.scalars(
            base.options(selectinload(Project.creator))
            .order_by(Project.created_at.desc(), Project.id.desc())
            .offset(offset)
            .limit(limit)
        )
    )
    total = db.scalar(
        select(func.count()).select_from(Project).where(
            Project.owner_user_id == user_id
        )
    ) or 0
    return rows, total


def project_list_response(
    *,
    rows: list[Project],
    total: int,
    limit: int,
    offset: int,
    query: str | None,
    creator: str | None,
) -> ProjectListResponse:
    return ProjectListResponse(
        count=len(rows),
        total=total,
        limit=limit,
        offset=offset,
        query=query,
        creator=creator,
        projects=[project_summary(project) for project in rows],
    )
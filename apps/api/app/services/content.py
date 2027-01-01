"""Creator and project persistence, serialization and visibility rules.

Authorization lives in the routers (they derive the user from the validated
session) and in the ownership queries here.  No route accepts a user id or
creator id from the client as proof of ownership.
"""
from __future__ import annotations

from datetime import timezone
from typing import Any

from sqlalchemy import case, exists, func, not_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.slugs import unique_slug
from app.core.ids import next_id
from app.db.models import RetiredSlug, ProjectRelease, Author, Category, License, Project, ProjectAsset, User
from app.schemas.content import (
    CatalogCategory,
    CatalogLicense,
    CatalogResponse,
    ContentType,
    CreatorCreateRequest,
    CreatorPublic,
    CategorySummary,
    CreatorSummary,
    CreatorUpdateRequest,
    LicenseSummary,
    ProjectCategoryOption,
    ProjectCreateRequest,
    ProjectDetail,
    ProjectListResponse,
    ProjectMetaResponse,
    ProjectSort,
    ProjectStatus,
    ProjectSummary,
    ProjectUpdateRequest,
    Visibility,
    WorkspaceCounts,
    WorkspaceResponse,
)
from app.services.auth import utcnow
from app.services.storage import get_asset_storage


class ContentConflict(Exception):
    """A state/conflict that maps to HTTP 409 without leaking private data."""

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class ContentValidation(Exception):
    """A referenced catalog entry does not exist; maps to HTTP 422."""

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
        category=(
            CategorySummary(slug=project.category.slug, name=project.category.name)
            if project.category is not None
            else None
        ),
        license=(
            LicenseSummary(
                name=project.license.name,
                commercial_use=project.license.commercial_use,
                modification_allowed=project.license.modification_allowed,
                attribution_required=project.license.attribution_required,
                source_url=project.license.source_url,
            )
            if project.license is not None
            else None
        ),
        created_at=_utc(project.created_at),
        updated_at=_utc(project.updated_at),
    )


def project_detail(project: Project) -> ProjectDetail:
    base = project_summary(project)
    public = project.status == "published" and project.visibility == "public"
    releases = []
    if public:
        current = {a.id: a for a in project.assets}
        for row in project.releases:
            snapshot = dict(row.snapshot)
            snapshot.update((project.release_notices or {}).get(str(row.number), {}))
            files = []
            for index, item in enumerate(snapshot["files"]):
                asset = current.get(item.get("asset_id"))
                url = None
                if matches_release_asset(asset, item):
                    url = f"/api/projects/{project.slug}/releases/{row.number}/files/{index}/download"
                files.append(dict(item, download_url=url))
            snapshot["files"] = files
            releases.append(dict(number=row.number, can_fork=_forkable(project, row), **snapshot))
    return ProjectDetail(**base.model_dump(), guide=project.guide, hardware=project.hardware, description=project.description,
                         releases=releases, lineage=project.lineage or [])


def matches_release_asset(asset, entry) -> bool:
    return bool(asset and entry.get("asset_id") == asset.id and asset.scan_state == "clean"
                and asset.storage_root == "approved" and asset.sha256 == entry["sha256"]
                and asset.size_bytes == entry["size"] and asset.original_filename == entry["filename"])


def _forkable(project: Project, row: ProjectRelease) -> bool:
    terms = row.snapshot["license"]
    current = project_summary(project).license
    if (project.release_notices or {}).get(str(row.number), {}).get("deprecated"):
        return False
    return bool(terms and current and current.modification_allowed is True
                and terms == current.model_dump() and len(project.lineage or []) < 32)


def _record_release(db: Session, project: Project, *, restored_from=None):
    if project.status != "published" or project.visibility != "public":
        return
    db.flush()
    db.refresh(project)
    assets = db.scalars(select(ProjectAsset).where(
        ProjectAsset.project_id == project.id, ProjectAsset.archived.is_(False)
    ).order_by(ProjectAsset.sort_order, ProjectAsset.id)).all()
    if any(a.scan_state != "clean" or a.storage_root != "approved" for a in assets):
        return
    base = project_summary(project)
    snapshot = dict(
        guide=project.guide, hardware=project.hardware,
        title=project.title, summary=project.summary, description=project.description,
        creator=base.creator.model_dump(), license=base.license.model_dump() if base.license else None,
        files=[dict(asset_id=a.id, filename=a.original_filename, sha256=a.sha256, size=a.size_bytes) for a in assets],
    )
    last = db.scalar(select(ProjectRelease).where(
        ProjectRelease.project_id == project.id
    ).order_by(ProjectRelease.number.desc()).limit(1))
    if last and all(last.snapshot.get(k) == v for k, v in snapshot.items()):
        return
    if restored_from:
        snapshot["restored_from"] = restored_from
    snapshot["released_at"] = utcnow().isoformat()
    from app.services.inbox import notify_release
    notify_release(db, project, last.number + 1 if last else 1)
    db.add(ProjectRelease(project_id=project.id, number=last.number + 1 if last else 1,
                          snapshot=snapshot))
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ContentConflict("Publication changed. Reload the project.") from exc


def get_creator_for_user(db: Session, user_id: int) -> Author | None:
    return db.scalar(select(Author).where(Author.user_id == user_id))


def get_public_creator(db: Session, slug: str) -> Author | None:
    return db.scalar(
        select(Author).where(Author.slug == slug, Author.slug.is_not(None))
    )


def catalog(db: Session) -> CatalogResponse:
    categories = db.scalars(
        select(Category).order_by(Category.name, Category.slug)
    ).all()
    licenses = db.scalars(select(License).order_by(License.name)).all()
    return CatalogResponse(
        categories=[
            CatalogCategory(
                id=category.id,
                slug=category.slug,
                name=category.name,
                parent_id=category.parent_id,
            )
            for category in categories
        ],
        licenses=[
            CatalogLicense(
                id=license.id,
                name=license.name,
                commercial_use=license.commercial_use,
                modification_allowed=license.modification_allowed,
                attribution_required=license.attribution_required,
                source_url=license.source_url,
            )
            for license in licenses
        ],
    )


def project_meta(db: Session) -> ProjectMetaResponse:
    rows = db.execute(
        select(Category.slug, Category.name, func.count(Project.id))
        .join(Project, Project.category_id == Category.id)
        .where(Project.status == "published", Project.visibility == "public")
        .group_by(Category.id, Category.slug, Category.name)
        .order_by(Category.name)
    ).all()
    return ProjectMetaResponse(
        categories=[
            ProjectCategoryOption(slug=slug, name=name, count=count)
            for slug, name, count in rows
        ],
        content_types=["3d_model", "image", "mixed", "none"],
    )


def _resolve_catalog(
    db: Session, category_id: int | None, license_id: int | None
) -> tuple[Category | None, License | None]:
    category = None
    if category_id is not None:
        category = db.get(Category, category_id)
        if category is None:
            raise ContentValidation("Unknown category_id")
    license = None
    if license_id is not None:
        license = db.get(License, license_id)
        if license is None:
            raise ContentValidation("Unknown license_id")
    return category, license


def _content_type_filter(
    statement, content_type: ContentType | None
):
    if content_type is None:
        return statement

    def has(asset_type: str):
        return exists(
            select(ProjectAsset.id).where(
                ProjectAsset.project_id == Project.id,
                ProjectAsset.asset_type == asset_type, ProjectAsset.archived.is_(False),
            )
        )

    if content_type == "3d_model":
        return statement.where(has("3d_model"))
    if content_type == "image":
        return statement.where(has("image"))
    if content_type == "mixed":
        return statement.where(has("3d_model"), has("image"))
    return statement.where(~has("3d_model"), ~has("image"), ~has("pcb"), ~has("firmware"))


def get_owned_project(db: Session, slug: str, user_id: int) -> Project | None:
    """Ownership is part of the query; a missing/foreign row is indistinguishable."""
    return db.scalar(
        select(Project).where(Project.slug == slug, Project.owner_user_id == user_id)
    )


def _all_project_assets_clean_condition():
    """Correlated predicate: no asset is pending, scanning, infected or failed."""
    return not_(
        exists().where(
            ProjectAsset.project_id == Project.id,
            ~(
                (ProjectAsset.scan_state == "clean")
                & (ProjectAsset.storage_root == "approved")
            ),
        )
    )


def get_public_project(db: Session, slug: str) -> Project | None:
    project = db.scalar(
        select(Project).where(
            Project.slug == slug,
            Project.status == "published",
            Project.visibility.in_(("public", "unlisted")),
            _all_project_assets_clean_condition(),
        )
    )
    return project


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
    if db.get(RetiredSlug, ("creator", slug)):
        raise ContentConflict("Creator address unavailable")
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
    db: Session, user: User, payload: ProjectCreateRequest, *, upstream=None, lineage=None
) -> Project:
    creator = get_creator_for_user(db, user.id)
    if creator is None:
        raise ContentConflict(
            "Create a creator profile before creating a project"
        )
    category, license = _resolve_catalog(
        db, payload.category_id, payload.license_id
    )
    slug = payload.slug or unique_slug(db, payload.title, Project, fallback="project")
    if db.get(RetiredSlug, ("project", slug)):
        raise ContentConflict("Project address unavailable")
    project = Project(
        id=next_id(db, "projects"),
        title=payload.title,
        slug=slug,
        summary=payload.summary or None,
        description=payload.description or None,
        upstream_project_id=upstream,
        lineage=lineage,
        owner_user_id=user.id,
        creator_author_id=creator.id,
        category_id=category.id if category is not None else None,
        license_id=license.id if license is not None else None,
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
    if "guide" in changes:
        project.guide = payload.guide.model_dump() if payload.guide else None
    if "hardware" in changes:
        project.hardware = payload.hardware.model_dump() if payload.hardware else None
    if project.lineage and changes.get("license_id", project.license_id) != project.license_id:
        raise ContentValidation("Forks must retain the original license")
    if "title" in changes and changes["title"] is not None:
        project.title = changes["title"]
    if "summary" in changes:
        project.summary = changes["summary"] or None
    if "description" in changes:
        project.description = changes["description"] or None
    if "visibility" in changes and changes["visibility"] is not None:
        project.visibility = changes["visibility"]
    if "category_id" in changes:
        category, _ = _resolve_catalog(db, changes["category_id"], None)
        project.category_id = category.id if category is not None else None
    if "license_id" in changes:
        _, license = _resolve_catalog(db, None, changes["license_id"])
        project.license_id = license.id if license is not None else None
    project.updated_at = utcnow()
    _record_release(db, project)
    db.commit()
    return project


def publish_project(db: Session, project: Project) -> Project:
    bad_asset_count = db.scalar(
        select(func.count())
        .select_from(ProjectAsset)
        .where(
            ProjectAsset.project_id == project.id,
            ~(
                (ProjectAsset.scan_state == "clean")
                & (ProjectAsset.storage_root == "approved")
            ),
        )
    )
    if bad_asset_count:
        raise ContentConflict(
            "Project cannot be published: all assets must complete a clean "
            "security scan first"
        )
    project.status = "published"
    project.updated_at = utcnow()
    _record_release(db, project)
    db.commit()
    return project


def unpublish_project(db: Session, project: Project) -> Project:
    project.status = "draft"
    project.updated_at = utcnow()
    db.commit()
    return project


def delete_project(db: Session, project: Project) -> None:
    if db.scalar(select(Project.id).where(Project.upstream_project_id == project.id).limit(1)):
        raise ContentConflict("Project has derived projects and cannot be deleted")
    asset_rows = db.execute(
        select(ProjectAsset.storage_key, ProjectAsset.storage_root).where(
            ProjectAsset.project_id == project.id
        )
    ).all()
    try:
        db.delete(project)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ContentConflict(
            "Project has derived projects and cannot be deleted"
        ) from exc
    # The database rows are gone.  Remove blobs after commit from the correct
    # root; a crash between commit and cleanup leaves an orphan blob, never a
    # dangling database row.
    storage = get_asset_storage()
    for storage_key, storage_root in asset_rows:
        if not storage_key:
            continue
        try:
            storage.delete(
                storage_key, quarantine=storage_root == "quarantine"
            )
        except Exception:
            # Keep the project deletion successful; the orphan is invisible
            # to the API and is swept by an operational job later.
            continue


def _public_project_statement(
    *,
    query: str | None,
    creator_slug: str | None,
    creator_author_id: int | None,
    category_slug: str | None,
):
    statement = select(Project).where(
        Project.status == "published",
        Project.visibility == "public",
        _all_project_assets_clean_condition(),
    )
    if creator_author_id is not None:
        statement = statement.where(
            Project.creator_author_id == creator_author_id
        )
    if query or creator_slug:
        statement = statement.join(Project.creator)
    if category_slug:
        statement = statement.join(Project.category).where(
            Category.slug == category_slug
        )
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


def _ordered_public_projects(
    statement,
    *,
    sort: ProjectSort,
    query: str | None,
):
    if sort == "updated":
        return statement.order_by(
            Project.updated_at.desc(), Project.id.desc()
        )
    if sort == "relevance" and query:
        pattern = f"%{query}%"
        return statement.order_by(
            case((Project.title.ilike(pattern), 0), else_=1),
            Project.created_at.desc(),
            Project.id.desc(),
        )
    return statement.order_by(Project.created_at.desc(), Project.id.desc())


def _list_projects(
    db: Session,
    *,
    query: str | None,
    creator_slug: str | None,
    creator_author_id: int | None,
    category_slug: str | None,
    content_type: ContentType | None,
    sort: ProjectSort,
    limit: int,
    offset: int,
) -> tuple[list[Project], int]:
    statement = _public_project_statement(
        query=query,
        creator_slug=creator_slug,
        creator_author_id=creator_author_id,
        category_slug=category_slug,
    )
    statement = _content_type_filter(statement, content_type)
    total = db.scalar(statement.with_only_columns(func.count())) or 0
    rows = list(
        db.scalars(
            _ordered_public_projects(
                statement, sort=sort, query=query
            )
            .options(
                selectinload(Project.creator),
                selectinload(Project.category),
                selectinload(Project.license),
            )
            .offset(offset)
            .limit(limit)
        )
    )
    return rows, total


def list_public_projects(
    db: Session,
    *,
    query: str | None = None,
    creator_slug: str | None = None,
    category_slug: str | None = None,
    content_type: ContentType | None = None,
    sort: ProjectSort = "created",
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Project], int]:
    return _list_projects(
        db,
        query=query,
        creator_slug=creator_slug,
        creator_author_id=None,
        category_slug=category_slug,
        content_type=content_type,
        sort=sort,
        limit=limit,
        offset=offset,
    )


def list_creator_public_projects(
    db: Session,
    *,
    creator_author_id: int,
    query: str | None = None,
    category_slug: str | None = None,
    content_type: ContentType | None = None,
    sort: ProjectSort = "created",
    limit: int = 24,
    offset: int = 0,
) -> tuple[list[Project], int]:
    return _list_projects(
        db,
        query=query,
        creator_slug=None,
        creator_author_id=creator_author_id,
        category_slug=category_slug,
        content_type=content_type,
        sort=sort,
        limit=limit,
        offset=offset,
    )


def public_activity(db: Session, user_id: int) -> dict[str, int]:
    """Aggregate existing published work only. Never inspect private bookmarks or visits."""
    from app.db.models import ProjectComment

    public = (Project.status == "published", Project.visibility == "public",
              _all_project_assets_clean_condition())
    own = select(Project.id).where(Project.owner_user_id == user_id, *public).correlate(None)
    roots = (ProjectComment.project_id.in_(own), ProjectComment.parent_id.is_(None),
             ProjectComment.hidden.is_(False))
    return {
        "releases": db.scalar(select(func.count()).select_from(ProjectRelease).where(
            ProjectRelease.project_id.in_(own))),
        "forks": db.scalar(select(func.count()).select_from(Project).where(
            Project.upstream_project_id.in_(own), Project.owner_user_id != user_id, *public)),
        "threads": db.scalar(select(func.count()).select_from(ProjectComment).where(*roots)),
        "contributions": db.scalar(select(func.count()).select_from(ProjectComment).where(
            *roots, ProjectComment.kind != "comment")),
    }


def workspace_summary(db: Session, user_id: int) -> WorkspaceResponse:
    row = db.execute(
        select(
            func.count().label("total"),
            func.count(case((Project.status == "draft", 1))).label("drafts"),
            func.count(
                case((Project.status == "published", 1))
            ).label("published"),
            func.count(
                case((Project.visibility == "private", 1))
            ).label("private"),
            func.count(
                case((Project.visibility == "unlisted", 1))
            ).label("unlisted"),
            func.count(case((Project.visibility == "public", 1))).label(
                "public"
            ),
        )
        .select_from(Project)
        .where(Project.owner_user_id == user_id)
    ).one()

    recent = list(
        db.scalars(
            select(Project)
            .where(Project.owner_user_id == user_id)
            .options(
                selectinload(Project.creator),
                selectinload(Project.category),
                selectinload(Project.license),
            )
            .order_by(Project.updated_at.desc(), Project.id.desc())
            .limit(5)
        )
    )
    return WorkspaceResponse(
        activity=public_activity(db, user_id),
        counts=WorkspaceCounts(
            total=row.total,
            drafts=row.drafts,
            published=row.published,
            private=row.private,
            unlisted=row.unlisted,
            public=row.public,
        ),
        recent=[project_summary(project) for project in recent],
    )


def list_owned_projects(
    db: Session,
    *,
    user_id: int,
    limit: int = 20,
    offset: int = 0,
    status: ProjectStatus | None = None,
    visibility: Visibility | None = None,
) -> tuple[list[Project], int]:
    base = select(Project).where(Project.owner_user_id == user_id)
    if status is not None:
        base = base.where(Project.status == status)
    if visibility is not None:
        base = base.where(Project.visibility == visibility)
    rows = list(
        db.scalars(
            base.options(selectinload(Project.creator))
            .order_by(Project.created_at.desc(), Project.id.desc())
            .offset(offset)
            .limit(limit)
        )
    )
    conditions: list[Any] = [Project.owner_user_id == user_id]
    if status is not None:
        conditions.append(Project.status == status)
    if visibility is not None:
        conditions.append(Project.visibility == visibility)
    total = db.scalar(
        select(func.count()).select_from(Project).where(*conditions)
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
    category: str | None = None,
    content_type: ContentType | None = None,
    sort: ProjectSort | None = None,
) -> ProjectListResponse:
    return ProjectListResponse(
        count=len(rows),
        total=total,
        limit=limit,
        offset=offset,
        query=query,
        creator=creator,
        category=category,
        content_type=content_type,
        sort=sort,
        projects=[project_summary(project) for project in rows],
    )

def fork_release(db: Session, user: User, slug: str, number: int) -> Project | None:
    source = get_public_project(db, slug)
    if source is None or source.visibility != "public":
        return None
    row = db.get(ProjectRelease, (source.id, number))
    if row is None:
        return None
    if not _forkable(source, row):
        raise ContentConflict("This release cannot be forked under its current terms")
    data = row.snapshot
    attribution = dict(slug=slug, number=number, title=data["title"],
                       creator=data["creator"], license=data["license"])
    payload = ProjectCreateRequest(
        title=data["title"], summary=data["summary"], description=data["description"],
        license_id=source.license_id,
    )
    return create_project(db, user, payload, upstream=source.id,
                          lineage=[*(source.lineage or []), attribution])


def followed_updates(db: Session, author_ids: list[int]) -> list[ProjectSummary]:
    if not author_ids:
        return []
    statement = _public_project_statement(
        query=None, creator_slug=None, creator_author_id=None, category_slug=None
    ).where(Project.creator_author_id.in_(author_ids))
    rows = db.scalars(statement.order_by(Project.updated_at.desc(), Project.id.desc()).limit(8))
    return [project_summary(row) for row in rows]

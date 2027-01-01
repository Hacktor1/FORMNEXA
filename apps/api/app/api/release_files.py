"""Original file references are resolved against live authorization and exact bytes."""
from hashlib import file_digest

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import _rate_limit, require_csrf_session
from app.db.models import AuthSession, Project, ProjectRelease
from app.db.session import get_db
from app.services.asset_delivery import asset_headers, _iter_file
from app.services.asset_service import get_owned_asset, admin_asset_response, create_asset
from app.services.asset_validation import AssetQuotaError, AssetStorageError, AssetValidationError
from app.services.auth import utcnow
from app.services.content import (
    get_owned_project, get_public_project, matches_release_asset, _forkable,
    _record_release, ContentConflict, project_summary,
)
from app.services.storage import get_asset_storage

router = APIRouter(prefix="/projects", tags=["releases"])


def missing():
    return HTTPException(404, "Release file unavailable")


def referenced(db, slug, number, index):
    project = get_public_project(db, slug)
    if not project or project.visibility != "public" or not (0 < number <= 2147483647):
        raise missing()
    release = db.get(ProjectRelease, (project.id, number))
    if not release or not 0 <= index < len(release.snapshot["files"]):
        raise missing()
    item = release.snapshot["files"][index]
    if not item.get("asset_id"):
        raise missing()
    asset = get_owned_asset(db, project, item["asset_id"])
    if not matches_release_asset(asset, item):
        raise missing()
    return project, release, asset


def verified_file(asset):
    try:
        stream = get_asset_storage().open(asset.storage_key)
    except OSError:
        raise missing() from None
    try:
        if file_digest(stream, "sha256").hexdigest() != asset.sha256:
            raise missing()
        stream.seek(0)
        return stream
    except Exception:
        stream.close()
        raise


@router.get("/{slug}/releases/{number}/files/{index}/download")
def download(slug: str, number: int, index: int, db: Session = Depends(get_db)):
    _, _, asset = referenced(db, slug, number, index)
    return StreamingResponse(_iter_file(verified_file(asset)), media_type=asset.mime_type,
                             headers=asset_headers(asset, inline=False))


@router.post("/me/{slug}/assets/{asset_id}/archive")
def archive(slug: str, asset_id: int, archived: bool, db: Session = Depends(get_db),
            session: AuthSession = Depends(require_csrf_session)):
    project = get_owned_project(db, slug, session.user.id)
    asset = get_owned_asset(db, project, asset_id) if project else None
    if not asset:
        raise missing()
    if not any(matches_release_asset(asset, item)
               for row in project.releases for item in row.snapshot["files"]):
        raise HTTPException(409, "Publish a clean release first")
    asset.archived = archived
    try:
        _record_release(db, project)
        db.commit()
    except ContentConflict as exc:
        raise HTTPException(409, exc.detail)
    return admin_asset_response(asset, project)


@router.post("/me/{slug}/inherit/{index}", status_code=201)
def inherit(slug: str, index: int, db: Session = Depends(get_db),
            session: AuthSession = Depends(require_csrf_session)):
    draft = get_owned_project(db, slug, session.user.id)
    if not draft or not draft.lineage or draft.visibility != "private" or draft.status != "draft":
        raise missing()
    _rate_limit([(f"inherit:{session.user.id}", 20, 60)])
    pinned = draft.lineage[-1]
    source, release, asset = referenced(db, pinned["slug"], pinned["number"], index)
    if (source.id != draft.upstream_project_id or draft.license_id != source.license_id
            or pinned["license"] != release.snapshot["license"] or not _forkable(source, release)):
        raise HTTPException(409, "License changed")
    if any(a.sha256 == asset.sha256 for a in draft.assets):
        raise HTTPException(409, "File already present")
    try:
        with verified_file(asset) as stream:
            copy = create_asset(db, draft, upload=UploadFile(file=stream), filename=asset.original_filename,
                                display_name=None, description=None, sort_order=None)
    except (AssetQuotaError, AssetStorageError, AssetValidationError) as exc:
        raise HTTPException(exc.status_code, exc.detail)
    return admin_asset_response(copy, draft)


class ReleaseNotice(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    note: str = Field(default="", max_length=500, pattern=r"^[^\x00]*$")
    deprecated: bool


def managed(db, session, slug, number):
    project = db.scalar(select(Project).where(
        Project.slug == slug, Project.owner_user_id == session.user.id,
        Project.status == "published", Project.visibility == "public",
    ).with_for_update())
    if not project or not 0 < number <= 2147483647:
        raise HTTPException(404, "Release unavailable")
    row = db.get(ProjectRelease, (project.id, number))
    if not row:
        raise HTTPException(404, "Release unavailable")
    return project, row


@router.patch("/me/{slug}/releases/{number}/notice")
def annotate(slug: str, number: int, payload: ReleaseNotice, db: Session = Depends(get_db),
             session: AuthSession = Depends(require_csrf_session)):
    project, _ = managed(db, session, slug, number)
    project.release_notices = {**(project.release_notices or {}), str(number): payload.model_dump()}
    db.commit()
    return payload


@router.post("/me/{slug}/releases/{number}/restore")
def restore(slug: str, number: int, expected: int, db: Session = Depends(get_db),
            session: AuthSession = Depends(require_csrf_session)):
    project, row = managed(db, session, slug, number)
    _rate_limit([(f"restore:{session.user.id}", 6, 60)])
    latest = project.releases[0]
    data = row.snapshot
    current = project_summary(project).license
    conflict = HTTPException(409, "Release or current project changed")
    if (latest.number != expected or number >= latest.number
            or (project.release_notices or {}).get(str(number), {}).get("deprecated")
            or data["license"] != (current.model_dump() if current else None)):
        raise conflict
    assets = {a.id: a for a in project.assets}
    active = {a.id for a in assets.values() if not a.archived}
    if (latest.snapshot.get("guide") != project.guide
            or latest.snapshot.get("hardware") != project.hardware
            or active != {item.get("asset_id") for item in latest.snapshot["files"]}
            or any(latest.snapshot[key] != getattr(project, key)
                   for key in ("title", "summary", "description"))):
        raise conflict
    selected = set()
    for item in data["files"]:
        asset = assets.get(item.get("asset_id"))
        if not matches_release_asset(asset, item):
            raise conflict
        with verified_file(asset):
            pass
        selected.add(asset.id)
    if (selected == active and data.get("guide") == project.guide
            and data.get("hardware") == project.hardware and all(data[key] == getattr(project, key)
                                    for key in ("title", "summary", "description"))):
        raise conflict
    if any(a.scan_state != "clean" or a.storage_root != "approved" for a in assets.values()):
        raise conflict
    for asset in assets.values():
        asset.archived = asset.id not in selected
    project.guide = data.get("guide")
    project.hardware = data.get("hardware")
    project.title, project.summary, project.description = data["title"], data["summary"], data["description"]
    project.updated_at = utcnow()
    try:
        _record_release(db, project, restored_from=number)
        db.commit()
    except ContentConflict as exc:
        raise HTTPException(409, exc.detail)
    return {"number": expected + 1}

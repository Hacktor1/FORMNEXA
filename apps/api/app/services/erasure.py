"""Remove an authenticated account without rewriting surviving fork snapshots."""
from sqlalchemy import delete, select, update
from fastapi import HTTPException

from app.db import models as m
from app.services.account_files import inventory
from app.services.quota import acquire_storage_quota_lock
from app.services.storage import get_asset_storage


def purge(db, keys):
    storage = get_asset_storage()
    for key in keys:
        if any(db.scalar(select(entity.id).where(entity.storage_key == key))
               for entity in (m.ProjectAsset, m.ModelFile)):
            continue
        try:
            for quarantine in (True, False):
                storage.delete(key, quarantine=quarantine)
        except (OSError, ValueError):
            continue
        db.execute(delete(m.PendingPurge).where(m.PendingPurge.key == key))
    db.commit()


def erase(db, user):
    uid = user.id
    acquire_storage_quota_lock(db, uid)
    current = db.scalar(select(m.User.password_hash).where(m.User.id == uid).with_for_update())
    if current != user.password_hash:
        raise HTTPException(409, "Account changed")
    projects = list(db.scalars(select(m.Project).filter_by(owner_user_id=uid).with_for_update()))
    ids = [p.id for p in projects]
    models = list(db.scalars(select(m.Model.id).filter_by(owner_user_id=uid).with_for_update()))
    creator = db.scalar(select(m.Author).filter_by(user_id=uid))
    lists = list(db.scalars(select(m.CollectionAccess.collection_id).filter_by(owner_id=uid)))
    keys = set()
    for _, file in inventory(db, uid):
        if file.scan_state == "scanning" or not file.storage_key:
            raise HTTPException(409, "Storage review required")
        keys.add(file.storage_key)
    db.add_all(m.PendingPurge(key=key) for key in keys)
    # SQLite developer installations do not necessarily enforce ON DELETE.
    def remove(entity, predicate):
        db.execute(delete(entity).where(predicate).execution_options(synchronize_session=False))

    for entity in (m.Notification, m.InboxSettings, m.CreatorFollow, m.AuthSession,
                   m.AuthToken, m.StorageQuotaLock):
        remove(entity, entity.user_id == uid)
    remove(m.CollectionModel, m.CollectionModel.collection_id.in_(lists) | m.CollectionModel.model_id.in_(models))
    remove(m.CollectionProject, m.CollectionProject.collection_id.in_(lists) | m.CollectionProject.project_id.in_(ids))
    remove(m.CollectionAccess, m.CollectionAccess.owner_id == uid)
    remove(m.Collection, m.Collection.id.in_(lists))
    remove(m.ModelFile, m.ModelFile.model_id.in_(models))
    remove(m.Model, m.Model.id.in_(models))
    remove(m.Notification, m.Notification.project_id.in_(ids))
    remove(m.ProjectComment, m.ProjectComment.project_id.in_(ids))
    remove(m.ProjectRelease, m.ProjectRelease.project_id.in_(ids))
    remove(m.ProjectAsset, m.ProjectAsset.project_id.in_(ids))
    # Preserve the existing immutable attribution on third-party derivatives.
    # Reserve public source routes so a new account cannot impersonate a source.
    pinned = set(db.scalars(select(m.Project.upstream_project_id).where(
        m.Project.upstream_project_id.in_(ids), m.Project.owner_user_id != uid)))
    for project in projects:
        if project.id in pinned or project.status == "published":
            db.add(m.RetiredSlug(kind="project", slug=project.slug))
    db.execute(update(m.Project).where(m.Project.upstream_project_id.in_(ids)).values(upstream_project_id=None))
    remove(m.Project, m.Project.id.in_(ids))
    if creator:
        remove(m.CreatorFollow, m.CreatorFollow.author_id == creator.id)
        authored = select(m.ProjectComment.id).where(m.ProjectComment.author_id == creator.id)
        remove(m.Notification, m.Notification.comment_id.in_(authored))
        db.execute(update(m.ProjectComment).where(m.ProjectComment.author_id == creator.id)
                   .values(body="", hidden=True))
        if creator.slug:
            db.add(m.RetiredSlug(kind="creator", slug=creator.slug))
        # Hidden thread roots may still have other authors' replies.
        creator.user_id = creator.slug = creator.description = creator.website = creator.profile_image = None
        creator.display_name = "Deleted creator"
        db.flush()
    db.execute(update(m.ContentReport).where(m.ContentReport.reporter_id == uid)
               .values(reporter_id=None, details=""))
    db.execute(update(m.AuthAuditEvent).where(m.AuthAuditEvent.user_id == uid)
               .values(user_id=None, ip_address=None, user_agent=None, details="{}"))
    db.add(m.AuthAuditEvent(event_type="account_removed", details="{}"))
    remove(m.User, m.User.id == uid)
    db.commit()
    if keys:
        purge(db, keys)


if __name__ == "__main__":
    import argparse
    from app.db.session import SessionLocal
    parser = argparse.ArgumentParser(description="Retry committed account file removals")
    parser.add_argument("--retry", required=True, action="store_true")
    parser.parse_args()
    with SessionLocal() as db:
        purge(db, list(db.scalars(select(m.PendingPurge.key).limit(100))))

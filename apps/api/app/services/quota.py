"""Shared account-storage quota accounting and per-user locking.

Project assets and model files deliberately share one account quota and one
per-user lock.  Keeping both operations in this module prevents a second,
incompatible locking mechanism and makes the quota invariant easy to audit.

The lock is a row in ``quota_locks`` taken with a portable upsert.  The write
lock is held by the current database transaction, so it is released only by
commit or rollback -- never before the upload transaction finishes.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import Model, ModelFile, Project, ProjectAsset

# Portable upsert used as a per-user write lock.  PostgreSQL locks the locked
# row; SQLite takes a database write lock.  Both reject/queue concurrent
# writers so quota checks cannot interleave with inserts.
_QUOTA_LOCK_SQL = text(
    "INSERT INTO quota_locks (user_id, updated_at) "
    "VALUES (:user_id, :now) "
    "ON CONFLICT (user_id) DO UPDATE SET updated_at = excluded.updated_at"
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def used_storage_bytes(db: Session, user_id: int) -> int:
    """Return total bytes owned by ``user_id`` across projects and models."""
    project_total = (
        db.execute(
            select(func.coalesce(func.sum(ProjectAsset.size_bytes), 0))
            .join(Project, ProjectAsset.project_id == Project.id)
            .where(Project.owner_user_id == user_id)
        ).scalar_one()
        or 0
    )
    model_total = (
        db.execute(
            select(func.coalesce(func.sum(ModelFile.size), 0))
            .join(Model, ModelFile.model_id == Model.id)
            .where(Model.owner_user_id == user_id)
        ).scalar_one()
        or 0
    )
    return int(project_total) + int(model_total)


def acquire_storage_quota_lock(db: Session, user_id: int) -> None:
    """Take the per-user quota lock for the current transaction.

    The row upsert acquires a PostgreSQL row lock (or SQLite write lock) that
    remains held until ``db.commit()`` or ``db.rollback()``.  Callers must not
    commit or rollback between acquiring the lock and their final quota check.
    """
    db.execute(_QUOTA_LOCK_SQL, {"user_id": user_id, "now": utcnow()})
    db.flush()
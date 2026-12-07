"""Alembic environment for FORMNEXA.

Paths are derived from this file, so migrations work from any CWD and
outside the original user directory.  The database URL comes from
``DATABASE_URL`` (or ``.env`` via pydantic-settings); ``alembic.ini`` is
only a fallback for tooling that reads it directly.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine, pool

# <repo>/apps/api/app/db/alembic/env.py -> <repo>/apps/api
_PKG_ROOT = Path(__file__).resolve().parents[3]
if str(_PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(_PKG_ROOT))

from app.core.config import settings  # noqa: E402
from app.db.models import Base  # noqa: E402

config = context.config
target_metadata = Base.metadata

url = os.getenv("DATABASE_URL") or settings.database_url
# configparser treats % as interpolation; escape it for URLs that contain it.
config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))


def run_migrations_offline() -> None:
    """Run migrations without a live DB connection (SQL generation)."""
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against the configured database."""
    connectable = create_engine(url, poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
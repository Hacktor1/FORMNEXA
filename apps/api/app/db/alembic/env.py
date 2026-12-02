"""Alembic configuration for the FORMNEXA backend.

Registers models so Alembic can autogenerate/apply migrations.

The `app` package lives at `<repo>/apps/api/app/`. We unconditionally add
that directory to `sys.path` so `import app.core.config`, `app.db.*` and
the `Base` metadata resolve regardless of the caller's CWD or how
Alembic pre-populates `sys.path`.

Run from the repo root:
    PYTHONPATH=apps/api  alembic -c apps/api/alembic.ini revision ...
"""
from __future__ import annotations

import os
import sys

from sqlalchemy import engine_from_config, pool

from alembic import context

# Absolute path of the directory that contains the `app` package
# (i.e. `<repo>/apps/api`). dirname(__file__) is
# `<repo>/apps/api/app/db/alembic`; three `..` brings us there.
_PKG_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..")
)

if _PKG_ROOT not in sys.path:
    sys.path.insert(0, _PKG_ROOT)

from app.core.config import settings  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.db.models import Base  # noqa: E402

config = context.config

# `target_metadata` feeds the autogenerate and MigrateScript logic.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (no DB connection)."""
    url = settings.database_url
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode (with a DB connection)."""
    connectable = engine
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

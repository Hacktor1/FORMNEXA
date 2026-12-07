"""Alembic migration tests (SQLite by default, PostgreSQL via -m postgres)."""
from sqlalchemy import create_engine, text

import pytest


def _counts(engine):
    with engine.connect() as connection:
        return {
            table: connection.execute(text(f"SELECT count(*) FROM {table}")).scalar()
            for table in (
                "authors",
                "categories",
                "licenses",
                "models",
                "model_files",
                "collections",
                "collection_models",
            )
        }


def test_fresh_sqlite_migration_from_other_working_dir(alembic_runner, tmp_path):
    db_path = tmp_path / "fresh.db"
    result = alembic_runner(
        "upgrade",
        "head",
        database_url=f"sqlite:///{db_path}",
        cwd="/tmp",
    )
    assert result.returncode == 0, result.stderr

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        assert _counts(engine) == {
            "authors": 5,
            "categories": 6,
            "licenses": 5,
            "models": 4,
            "model_files": 0,
            "collections": 0,
            "collection_models": 0,
        }
        with engine.connect() as connection:
            assert (
                connection.execute(
                    text("SELECT display_name FROM authors WHERE display_name = 'Proprietary'")
                ).scalar()
                == "Proprietary"
            )
            assert (
                connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar()
                == "0001_init"
            )
            # The category slug index must exist and be unique.
            indexes = {
                row[1]
                for row in connection.execute(
                    text("PRAGMA index_list('categories')")
                ).fetchall()
            }
            assert "ix_categories_slug" in indexes
    finally:
        engine.dispose()


def test_downgrade_and_reupgrade_on_sqlite(alembic_runner, tmp_path):
    db_path = tmp_path / "roundtrip.db"
    url = f"sqlite:///{db_path}"

    upgraded = alembic_runner("upgrade", "head", database_url=url, cwd="/tmp")
    assert upgraded.returncode == 0, upgraded.stderr

    downgraded = alembic_runner("downgrade", "base", database_url=url, cwd="/tmp")
    assert downgraded.returncode == 0, downgraded.stderr

    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            assert (
                connection.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table' AND name='models'")
                ).fetchone()
                is None
            )
    finally:
        engine.dispose()

    re_upgraded = alembic_runner("upgrade", "head", database_url=url, cwd="/tmp")
    assert re_upgraded.returncode == 0, re_upgraded.stderr
    engine = create_engine(url)
    try:
        assert _counts(engine)["models"] == 4
    finally:
        engine.dispose()


@pytest.mark.postgres
def test_fresh_postgres_migration(pg_url, alembic_runner):
    """Requires an empty TEST_DATABASE_URL (CI creates it per job)."""
    result = alembic_runner("upgrade", "head", database_url=pg_url, cwd="/tmp")
    assert result.returncode == 0, result.stderr

    engine = create_engine(pg_url)
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar() == "0001_init"
            assert connection.execute(text("SELECT count(*) FROM models")).scalar() == 4
            assert (
                connection.execute(
                    text(
                        "SELECT display_name FROM authors "
                        "WHERE id = (SELECT author_id FROM models WHERE slug = 'smart-lock')"
                    )
                ).scalar()
                == "Proprietary"
            )
    finally:
        engine.dispose()
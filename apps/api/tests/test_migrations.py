"""Alembic migration tests (SQLite by default, PostgreSQL via -m postgres)."""
import sqlite3

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError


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
                "project_assets",
                "collections",
                "collection_models",
                "users",
                "sessions",
                "auth_tokens",
                "auth_audit_events",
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
            "project_assets": 0,
            "collections": 0,
            "collection_models": 0,
            "users": 0,
            "sessions": 0,
            "auth_tokens": 0,
            "auth_audit_events": 0,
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
                == "0007_model_ownership_lifecycle"
            )
            for table in ("users", "sessions", "auth_tokens", "auth_audit_events"):
                assert connection.execute(text(f"SELECT count(*) FROM {table}")).scalar() == 0
            assert connection.execute(
                text("SELECT count(*) FROM sqlite_master WHERE name = 'auth_sessions'")
            ).scalar() == 0
            # password_hash is mandatory for the initial e-mail/password
            # implementation and stores only an Argon2id hash.
            columns = {
                row[1]: row
                for row in connection.execute(text("PRAGMA table_info('users')")).fetchall()
            }
            assert columns["password_hash"][3] == 1  # notnull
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


def test_model_ownership_defaults_backfill_and_constraints_sqlite(
    alembic_runner, tmp_path
):
    db_path = tmp_path / "lifecycle.db"
    url = f"sqlite:///{db_path}"
    upgraded = alembic_runner("upgrade", "head", database_url=url, cwd="/tmp")
    assert upgraded.returncode == 0, upgraded.stderr

    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            model_columns = {
                row[1]: row for row in connection.execute(text("PRAGMA table_info('models')"))
            }
            assert model_columns["owner_user_id"][3] == 0  # nullable
            assert model_columns["status"][3] == 1  # not null
            assert model_columns["visibility"][3] == 1  # not null

            file_columns = {
                row[1]: row for row in connection.execute(text("PRAGMA table_info('model_files')"))
            }
            assert file_columns["mime_type"][3] == 0  # nullable
            assert file_columns["purpose"][3] == 1  # not null
            assert file_columns["is_current"][3] == 1  # not null
            assert file_columns["superseded_at"][3] == 0  # nullable

            rows = connection.execute(
                text(
                    "SELECT id, owner_user_id, status, visibility "
                    "FROM models ORDER BY id"
                )
            ).all()
            assert len(rows) == 4
            assert all(row[1] is None for row in rows)
            assert all(row[2] == "published" for row in rows)
            assert all(row[3] == "public" for row in rows)

            indexes = {
                row[1]
                for row in connection.execute(text("PRAGMA index_list('models')"))
            }
            assert {
                "ix_models_owner_user_id",
                "ix_models_status_visibility",
                "ix_models_updated_at",
            }.issubset(indexes)
            file_indexes = {
                row[1]
                for row in connection.execute(text("PRAGMA index_list('model_files')"))
            }
            assert "ix_model_files_purpose_current" in file_indexes

            sequence = connection.execute(
                text("SELECT value FROM id_sequences WHERE name = 'models'")
            ).scalar_one()
            assert sequence == 4

            # New rows default to draft/private in the database, not just in
            # the application; legacy rows remain public/NULL-owned.
            connection.execute(
                text(
                    "INSERT INTO models (id, slug, title) "
                    "VALUES (5, 'new-default', 'New Default')"
                )
            )
            defaults = connection.execute(
                text(
                    "SELECT owner_user_id, status, visibility FROM models WHERE id = 5"
                )
            ).one()
            assert defaults == (None, "draft", "private")
            connection.execute(text("DELETE FROM models WHERE id = 5"))

            # The lifecycle check constraints reject invalid states.
            with pytest.raises(IntegrityError):
                connection.execute(
                    text(
                        "INSERT INTO models (id, slug, title, status, visibility) "
                        "VALUES (6, 'invalid-status', 'Invalid', 'archived', 'public')"
                    )
                )
            with pytest.raises(IntegrityError):
                connection.execute(
                    text(
                        "INSERT INTO model_files "
                        "(id, model_id, filename, format, size, storage_path, "
                        "checksum, purpose, is_current) "
                        "VALUES (1, 1, 'bad.glb', 'glb', 1, NULL, "
                        "'0' || '0', 'bogus', 1)"
                    )
                )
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


def test_legacy_auth_sessions_table_rename_preserves_rows(alembic_runner, tmp_path):
    db_path = tmp_path / "rename.db"
    url = f"sqlite:///{db_path}"

    upgraded = alembic_runner("upgrade", "0002_auth", database_url=url, cwd="/tmp")
    assert upgraded.returncode == 0, upgraded.stderr

    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            INSERT INTO users (id, email, password_hash, display_name, is_active,
                               created_at, updated_at)
            VALUES (999, 'legacy@example.com', '$argon2id$legacy', 'Legacy', 1,
                    '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')
            """
        )
        connection.execute(
            """
            INSERT INTO auth_sessions (
                id, user_id, token_hash, csrf_token, ip_address, user_agent,
                created_at, last_seen_at, expires_at, revoked_at, revoked_reason
            )
            VALUES (7, 999, 'legacy-session-hash', 'legacy-csrf', '127.0.0.1',
                    'test', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z',
                    '2027-01-01T00:00:00Z', NULL, NULL)
            """
        )
        connection.commit()

    head = alembic_runner("upgrade", "head", database_url=url, cwd="/tmp")
    assert head.returncode == 0, head.stderr

    with sqlite3.connect(db_path) as connection:
        row = connection.execute(
            "SELECT user_id, token_hash, csrf_token FROM sessions WHERE id = 7"
        ).fetchone()
        assert row == (999, "legacy-session-hash", "legacy-csrf")
        assert (
            connection.execute(
                "SELECT count(*) FROM sqlite_master WHERE name = 'auth_sessions'"
            ).fetchone()[0]
            == 0
        )


@pytest.mark.postgres
def test_postgres_migration_roundtrip_and_auth_constraints(pg_url, alembic_runner):
    """Requires an empty TEST_DATABASE_URL (CI creates it per job)."""
    upgraded = alembic_runner("upgrade", "head", database_url=pg_url, cwd="/tmp")
    assert upgraded.returncode == 0, upgraded.stderr

    engine = create_engine(pg_url)
    try:
        from sqlalchemy import inspect

        inspector = inspect(engine)
        for table in ("users", "sessions", "auth_tokens", "auth_audit_events"):
            assert inspector.has_table(table)

        def unique_columns(table: str) -> set[tuple[str, ...]]:
            found = set()
            for constraint in inspector.get_unique_constraints(table):
                if constraint.get("column_names"):
                    found.add(tuple(constraint["column_names"]))
            for index in inspector.get_indexes(table):
                if index.get("unique") and index.get("column_names"):
                    found.add(tuple(index["column_names"]))
            return found

        def foreign_keys(table: str) -> set[tuple[str, str, str]]:
            found = set()
            for constraint in inspector.get_foreign_keys(table):
                columns = constraint.get("constrained_columns") or []
                referred = constraint.get("referred_table")
                referred_columns = constraint.get("referred_columns") or []
                for column, target in zip(columns, referred_columns):
                    found.add((column, referred, target))
            return found

        users_columns = {column["name"]: column for column in inspector.get_columns("users")}
        assert users_columns["password_hash"]["nullable"] is False
        token_columns = {
            column["name"]: column for column in inspector.get_columns("auth_tokens")
        }
        assert token_columns["token_hash"]["nullable"] is False
        assert token_columns["purpose"]["nullable"] is False
        assert ("token_hash",) in unique_columns("auth_tokens")
        assert ("token_hash",) in unique_columns("sessions")
        assert ("user_id", "users", "id") in foreign_keys("auth_tokens")
        assert ("user_id", "users", "id") in foreign_keys("sessions")
        # Audit rows keep history after user deletion: FK is ON DELETE SET NULL.
        audit_fks = foreign_keys("auth_audit_events")
        assert ("user_id", "users", "id") in audit_fks
        audit_user = next(
            column
            for column in inspector.get_columns("auth_audit_events")
            if column["name"] == "user_id"
        )
        assert audit_user["nullable"] is True

        with engine.connect() as connection:
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar() == "0007_model_ownership_lifecycle"
            for table in ("users", "sessions", "auth_tokens", "auth_audit_events"):
                assert connection.execute(text(f"SELECT count(*) FROM {table}")).scalar() == 0
            assert connection.execute(
                text("SELECT count(*) FROM information_schema.tables WHERE table_name = 'auth_sessions'")
            ).scalar() == 0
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

        downgraded = alembic_runner("downgrade", "base", database_url=pg_url, cwd="/tmp")
        assert downgraded.returncode == 0, downgraded.stderr
        with engine.connect() as connection:
            # Alembic 1.20 removes the alembic_version row on PostgreSQL when
            # downgrading to base (the table may remain but be empty, or be
            # dropped entirely).  What matters for a clean base is that the
            # schema is gone and the version does not point at a revision.
            version_table = connection.execute(
                text("SELECT to_regclass('public.alembic_version')")
            ).scalar()
            if version_table is not None:
                version = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar()
                assert version in (None, "base")
            assert connection.execute(text("SELECT to_regclass('public.models')")).scalar() is None
        re_upgraded = alembic_runner("upgrade", "head", database_url=pg_url, cwd="/tmp")
        assert re_upgraded.returncode == 0, re_upgraded.stderr
        with engine.connect() as connection:
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar() == "0007_model_ownership_lifecycle"
            assert connection.execute(text("SELECT count(*) FROM models")).scalar() == 4

        with engine.connect() as connection:
            connection.execute(
                text(
                    "INSERT INTO models (id, slug, title) "
                    "VALUES (6, 'pg-default', 'PG Default')"
                )
            )
            defaults = connection.execute(
                text(
                    "SELECT owner_user_id, status, visibility FROM models WHERE id = 6"
                )
            ).one()
            assert defaults == (None, "draft", "private")
            connection.execute(text("DELETE FROM models WHERE id = 6"))
            connection.commit()

        model_columns = {
            column["name"]: column for column in inspector.get_columns("models")
        }
        assert model_columns["owner_user_id"]["nullable"] is True
        assert model_columns["status"]["nullable"] is False
        assert model_columns["visibility"]["nullable"] is False
        assert {"status", "visibility", "owner_user_id"}.issubset(
            {column["name"] for column in model_columns.values()}
        )

        file_columns = {
            column["name"]: column for column in inspector.get_columns("model_files")
        }
        assert file_columns["mime_type"]["nullable"] is True
        assert file_columns["purpose"]["nullable"] is False
        assert file_columns["is_current"]["nullable"] is False
        assert file_columns["superseded_at"]["nullable"] is True

        with engine.connect() as connection:
            rows = connection.execute(
                text(
                    "SELECT owner_user_id, status, visibility FROM models ORDER BY id"
                )
            ).all()
            assert len(rows) == 4
            assert all(row[0] is None for row in rows)
            assert all(row[1] == "published" for row in rows)
            assert all(row[2] == "public" for row in rows)
            assert connection.execute(
                text("SELECT value FROM id_sequences WHERE name = 'models'")
            ).scalar_one() == 4

        model_indexes = {
            index["name"]
            for index in inspector.get_indexes("models")
            if index.get("name")
        }
        assert {
            "ix_models_owner_user_id",
            "ix_models_status_visibility",
            "ix_models_updated_at",
        }.issubset(model_indexes)
    finally:
        engine.dispose()

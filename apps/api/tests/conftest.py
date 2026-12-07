"""Shared pytest setup.

The database URL is configured before any application module is imported
because ``app.db.session`` builds its engine at import time.  Tests use a
throwaway SQLite database that is migrated with Alembic.
"""
from __future__ import annotations

import atexit
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

API_ROOT = Path(__file__).resolve().parents[1]

_TMPDIR = Path(tempfile.mkdtemp(prefix="formnexa-tests-"))
atexit.register(shutil.rmtree, _TMPDIR, True)

os.environ["APP_ENV"] = "test"
os.environ["SECRET_KEY"] = "test-secret-key-" + "x" * 40
os.environ["DATABASE_URL"] = f"sqlite:///{_TMPDIR / 'test.db'}"
os.environ["CORS_ORIGINS"] = "http://localhost:3000,http://127.0.0.1:3000"


def run_alembic(
    *args: str,
    database_url: str | None = None,
    cwd: str | Path | None = None,
) -> subprocess.CompletedProcess:
    """Run Alembic as a subprocess (also exercises the CLI entry point)."""
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url or os.environ["DATABASE_URL"]
    env["APP_ENV"] = "test"
    env["SECRET_KEY"] = "test-secret-key-" + "x" * 40
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            str(API_ROOT / "alembic.ini"),
            *args,
        ],
        cwd=str(cwd or API_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )


@pytest.fixture(scope="session", autouse=True)
def prepare_database():
    """Create and migrate the test database exactly once per session."""
    result = run_alembic("upgrade", "head")
    assert result.returncode == 0, (
        f"alembic upgrade failed:\n{result.stdout}\n{result.stderr}"
    )
    yield


@pytest.fixture(scope="session")
def alembic_runner():
    """Return the subprocess-based Alembic runner for migration tests."""
    return run_alembic


@pytest.fixture(scope="session")
def pg_url() -> str:
    """PostgreSQL URL for the optional migration tests (TEST_DATABASE_URL)."""
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    return url
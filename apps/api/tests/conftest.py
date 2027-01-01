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
from fastapi.testclient import TestClient
from sqlalchemy import delete

# Create and migrate the test database before importing the application:
# app.db.session builds its engine at import time and otherwise falls back to
# the development database.
_TMPDIR = Path(tempfile.mkdtemp(prefix="formnexa-tests-"))
atexit.register(shutil.rmtree, _TMPDIR, True)

os.environ["APP_ENV"] = "test"
os.environ["SECRET_KEY"] = "test-secret-key-" + "x" * 40
# When CI or a developer provides TEST_DATABASE_URL, use that database for the
# whole session (including every test module), not just the PostgreSQL-marker
# test. Otherwise fall back to the throwaway SQLite database below.
_pg_url = os.getenv("TEST_DATABASE_URL")
if _pg_url:
    os.environ["DATABASE_URL"] = _pg_url
else:
    os.environ["DATABASE_URL"] = f"sqlite:///{_TMPDIR / 'test.db'}"
os.environ["FORMNEXA_ASSET_STORAGE_ROOT"] = str(_TMPDIR / "storage")
os.environ["CORS_ORIGINS"] = "http://localhost:3000,http://127.0.0.1:3000"
# Deterministic unit-test scanner: no external antivirus, synchronous scan so
# every asset/file has a terminal state before the request returns.  Dedicated
# tests exercise the async worker and fail-closed outcomes separately.
os.environ["FORMNEXA_SCANNER_BACKEND"] = "fake"
os.environ["FORMNEXA_SCAN_MODE"] = "sync"
os.environ["FORMNEXA_SCAN_WORKER_ENABLED"] = "false"

from sqlalchemy import select

from app.db.models import Author, Project, User
from app.db.session import SessionLocal
from app.main import app
from app.services.email import OutgoingEmail, get_email_sender
from app.services.rate_limit import rate_limiter

from app.db.models import (
    AuthAuditEvent,
    ContentReport,
    AuthSession,
    AuthToken,
    Author,
    Model,
    ModelFile,
    Project,
    ProjectAsset,
    User,
)
from app.db.session import SessionLocal
from app.main import app
from app.services.email import OutgoingEmail, get_email_sender
from app.services.rate_limit import rate_limiter

API_ROOT = Path(__file__).resolve().parents[1]

PASSWORD = "Correct-Horse-42-Battery!"
CSRF_HEADER = "X-CSRF-Token"


class ContentFakeEmailSender:
    def __init__(self) -> None:
        self.messages: list[OutgoingEmail] = []

    def send(self, message: OutgoingEmail) -> None:
        self.messages.append(message)


@pytest.fixture()
def content_client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def content_fake_email(monkeypatch):
    sender = ContentFakeEmailSender()
    app.dependency_overrides[get_email_sender] = lambda: sender
    rate_limiter.reset()
    yield sender
    app.dependency_overrides.clear()


def _clear_content_data() -> None:
    from app.db.models import RetiredSlug, PendingPurge
    with SessionLocal() as db:
        db.execute(delete(AuthAuditEvent))
        db.execute(delete(ContentReport))
        db.execute(delete(RetiredSlug))
        db.execute(delete(PendingPurge))
        db.execute(delete(AuthSession))
        db.execute(delete(AuthToken))
        db.execute(delete(ProjectAsset))
        from app.db.models import ProjectRelease, CreatorFollow, ProjectComment
        db.execute(delete(ProjectComment))
        db.execute(delete(CreatorFollow))
        db.execute(delete(ProjectRelease))
        db.execute(delete(Project))
        # Remove models/files created by tests so per-account quotas and
        # sequence reuse cannot leak bytes between tests. Legacy NULL-owned
        # seed models and their curated rows stay.
        db.execute(
            delete(ModelFile).where(
                ModelFile.model_id.in_(
                    select(Model.id).where(Model.owner_user_id.is_not(None))
                )
            )
        )
        db.execute(delete(Model).where(Model.owner_user_id.is_not(None)))
        # Keep legacy seed authors (NULL user_id/slug); remove only creator
        # profiles created by tests.
        db.execute(
            delete(Author).where(
                (Author.user_id.is_not(None)) | (Author.slug.is_not(None))
            )
        )
        db.execute(delete(User))
        db.commit()


@pytest.fixture(autouse=True)
def clean_asset_storage():
    root = Path(os.environ["FORMNEXA_ASSET_STORAGE_ROOT"])
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True, exist_ok=True)
    yield
    shutil.rmtree(root, ignore_errors=True)


@pytest.fixture(autouse=True)
def clean_content_data():
    _clear_content_data()
    rate_limiter.reset()
    yield
    _clear_content_data()


def unique_content_email(prefix: str = "maker") -> str:
    import uuid

    return f"{prefix}.{uuid.uuid4().hex}@example.com"


def token_from_message(message: OutgoingEmail, path: str) -> str:
    import re

    match = re.search(rf"{re.escape(path)}\?token=([A-Za-z0-9_\-]+)", message.text)
    assert match, message.text
    return match.group(1)


def create_verified_content(
    client: TestClient,
    sender: ContentFakeEmailSender,
    email: str | None = None,
    password: str = PASSWORD,
    name: str = "Test Maker",
) -> dict[str, str]:
    email = email or unique_content_email()
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "name": name},
    )
    assert response.status_code == 202, response.text
    token = token_from_message(sender.messages[-1], "/verify-email")
    verified = client.post("/api/auth/email/verify", json={"token": token})
    assert verified.status_code == 200, verified.text
    login_response = client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )
    assert login_response.status_code == 200, login_response.text
    return {
        "email": email,
        "password": password,
        "csrf_token": login_response.json()["csrf_token"],
    }


def content_headers(csrf_token: str) -> dict[str, str]:
    return {CSRF_HEADER: csrf_token}


def create_creator_via_api(
    client: TestClient,
    csrf_token: str,
    *,
    display_name: str,
    slug: str | None = None,
    biography: str | None = None,
    profile_image_url: str | None = None,
    website: str | None = None,
):
    payload: dict[str, object] = {"display_name": display_name}
    if slug is not None:
        payload["slug"] = slug
    if biography is not None:
        payload["biography"] = biography
    if profile_image_url is not None:
        payload["profile_image_url"] = profile_image_url
    if website is not None:
        payload["website"] = website
    return client.post(
        "/api/creators",
        json=payload,
        headers=content_headers(csrf_token),
    )


def create_project_via_api(
    client: TestClient,
    csrf_token: str,
    *,
    title: str,
    slug: str | None = None,
    summary: str | None = None,
    description: str | None = None,
):
    payload: dict[str, object] = {"title": title}
    if slug is not None:
        payload["slug"] = slug
    if summary is not None:
        payload["summary"] = summary
    if description is not None:
        payload["description"] = description
    return client.post(
        "/api/projects",
        json=payload,
        headers=content_headers(csrf_token),
    )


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
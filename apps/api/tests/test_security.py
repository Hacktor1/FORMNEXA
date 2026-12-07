"""Configuration security tests (production guards + CORS)."""
from pathlib import Path
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import (
    _DEFAULT_DB_PASSWORDS,
    _PLACEHOLDER_SECRETS,
    Settings,
)
from app.main import app

client = TestClient(app)

PROD_DB = "postgresql+psycopg://formnexa:unique-test-db-password@localhost:5432/formnexa"
EXAMPLE_ENV = Path(__file__).resolve().parents[3] / ".env.example"


def _example_value(key: str) -> str:
    """Read a value from the committed .env.example template."""
    for raw in EXAMPLE_ENV.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        name, separator, value = line.partition("=")
        if separator and name.strip() == key:
            return value.strip().strip("'\"")
    raise AssertionError(f"{key} not found in {EXAMPLE_ENV}")


def test_production_requires_secret_key():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="",
            database_url=PROD_DB,
        )


def test_production_rejects_short_secret_key():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="too-short",
            database_url=PROD_DB,
        )


def test_production_rejects_placeholder_secret_key():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="change-me-in-production",
            database_url=PROD_DB,
        )


def test_production_requires_unique_database_password():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="x" * 40,
            database_url="postgresql+psycopg://formnexa@localhost:5432/formnexa",
        )


def test_production_rejects_default_database_password():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="x" * 40,
            database_url="postgresql+psycopg://formnexa:password@localhost:5432/formnexa",
        )


def test_production_rejects_sqlite():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="x" * 40,
            database_url="sqlite:///./formnexa-dev.db",
        )


def test_production_rejects_cors_wildcard():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="x" * 40,
            database_url=PROD_DB,
            cors_origins="*",
        )


def test_development_generates_an_ephemeral_secret():
    first = Settings(_env_file=None, app_env="test", secret_key="", database_url="sqlite:///x.db")
    second = Settings(_env_file=None, app_env="test", secret_key="", database_url="sqlite:///x.db")
    assert first.secret_key and second.secret_key
    assert first.secret_key != second.secret_key


def test_cors_allows_configured_origin():
    response = client.get(
        "/api/models", headers={"Origin": "http://localhost:3000"}
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_rejects_unknown_origin():
    response = client.get(
        "/api/models", headers={"Origin": "https://evil.example"}
    )
    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_env_example_placeholders_are_registered():
    assert _example_value("POSTGRES_PASSWORD") in _DEFAULT_DB_PASSWORDS
    assert _example_value("SECRET_KEY") in _PLACEHOLDER_SECRETS


@pytest.mark.parametrize("key", ["POSTGRES_PASSWORD", "SECRET_KEY"])
def test_env_example_placeholders_are_rejected_in_production(key):
    value = _example_value(key)
    if key == "POSTGRES_PASSWORD":
        database_url = (
            "postgresql+psycopg://formnexa:"
            f"{quote(value, safe='')}@localhost:5432/formnexa"
        )
        with pytest.raises(ValidationError):
            Settings(
                _env_file=None,
                app_env="production",
                secret_key="x" * 40,
                database_url=database_url,
            )
    else:
        with pytest.raises(ValidationError):
            Settings(
                _env_file=None,
                app_env="production",
                secret_key=value,
                database_url=PROD_DB,
            )


def test_production_accepts_unique_secret_and_database_password():
    settings = Settings(
        _env_file=None,
        app_env="production",
        secret_key="a-unique-secret-key-" + "x" * 40,
        database_url="postgresql+psycopg://formnexa:***@localhost:5432/formnexa",
    )
    assert settings.secret_key.startswith("a-unique-secret-key-")
    assert settings.database_url.endswith("/formnexa")

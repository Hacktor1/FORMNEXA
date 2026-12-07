"""Configuration security tests (production guards + CORS)."""
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import app

client = TestClient(app)

PROD_DB = "postgresql+psycopg://formnexa:correct-horse-battery@localhost:5432/formnexa"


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
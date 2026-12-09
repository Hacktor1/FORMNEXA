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

# Test-only credentials.  Never a real production password.
PROD_DB_PASSWORD = "test-only-db-password-not-for-production-2026-12-07"
PROD_DB = f"postgresql+psycopg://formnexa:{PROD_DB_PASSWORD}@localhost:5432/formnexa"
DB_PASSWORD_FIFTEEN = "correct-horse-1"
DB_PASSWORD_SIXTEEN = "correct-horse-12"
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


@pytest.mark.parametrize("secret", sorted(_PLACEHOLDER_SECRETS))
def test_production_rejects_every_placeholder_secret(secret):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key=secret,
            database_url=PROD_DB,
        )


@pytest.mark.parametrize("password", sorted(_DEFAULT_DB_PASSWORDS))
def test_production_rejects_every_default_database_password(password):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="x" * 40,
            database_url=(
                "postgresql+psycopg://formnexa:"
                f"{password}@localhost:5432/formnexa"
            ),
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


def test_production_rejects_fifteen_character_database_password():
    assert len(DB_PASSWORD_FIFTEEN) == 15
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="x" * 40,
            database_url=(
                "postgresql+psycopg://formnexa:"
                f"{DB_PASSWORD_FIFTEEN}@localhost:5432/formnexa"
            ),
        )


def test_production_accepts_sixteen_character_database_password():
    assert len(DB_PASSWORD_SIXTEEN) == 16
    settings = Settings(
        _env_file=None,
        app_env="production",
        app_public_url="https://formnexa.example",
        secret_key="x" * 40,
        database_url=(
            "postgresql+psycopg://formnexa:"
            f"{DB_PASSWORD_SIXTEEN}@localhost:5432/formnexa"
        ),
    )
    assert settings.database_url.endswith("/formnexa")


@pytest.mark.parametrize("mode", ["none", "console_file"])
def test_production_startup_rejects_non_smtp_email(monkeypatch, mode):
    from app.core.config import settings
    from app.main import create_app

    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "email_mode", mode)
    with pytest.raises(RuntimeError, match="EMAIL_MODE=smtp"):
        create_app()


def test_production_startup_accepts_smtp_configuration(monkeypatch):
    from app.core.config import settings
    from app.main import create_app

    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "email_mode", "smtp")
    monkeypatch.setattr(settings, "smtp_host", "smtp.example")
    monkeypatch.setattr(settings, "smtp_ssl", False)
    monkeypatch.setattr(settings, "smtp_starttls", True)

    app = create_app()
    assert app.title == "FORMNEXA API"


def test_staging_requires_production_hardening():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="staging",
            secret_key="",
            database_url="sqlite:///x.db",
        )


def test_staging_accepts_production_like_config():
    settings = Settings(
        _env_file=None,
        app_env="staging",
        app_public_url="https://formnexa.example",
        secret_key="x" * 40,
        database_url=PROD_DB,
    )
    assert settings.app_env == "staging"


def test_staging_does_not_generate_ephemeral_secret():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="staging",
            secret_key="",
            database_url=PROD_DB,
        )


def test_production_public_url_must_use_https():
    with pytest.raises(ValidationError, match="HTTPS"):
        Settings(
            _env_file=None,
            app_env="production",
            app_public_url="http://formnexa.example",
            secret_key="x" * 40,
            database_url=PROD_DB,
        )


@pytest.mark.parametrize(
    "url",
    [
        "https://formnexa.example/api",
        "https://user:pass@formnexa.example",
        "https://formnexa.example/path?x=1",
    ],
)
def test_public_url_must_be_bare_https_origin(url):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            app_public_url=url,
            secret_key="x" * 40,
            database_url=PROD_DB,
        )


def test_access_token_expiry_must_be_positive():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="test",
            secret_key="x" * 40,
            access_token_expire_minutes=0,
            database_url="sqlite:///x.db",
        )


def test_security_docs_list_all_configured_placeholders():
    docs = (Path(__file__).resolve().parents[3] / "docs/SECURITY.md").read_text(
        encoding="utf-8"
    )
    for placeholder in _PLACEHOLDER_SECRETS | _DEFAULT_DB_PASSWORDS:
        assert placeholder in docs, f"{placeholder} missing from docs/SECURITY.md"
    assert "changeme-123" not in docs


def test_production_requires_smtp_host_when_email_mode_is_smtp():
    with pytest.raises(ValidationError, match="SMTP_HOST"):
        Settings(
            _env_file=None,
            app_env="production",
            app_public_url="https://formnexa.example",
            secret_key="x" * 40,
            database_url=PROD_DB,
            email_mode="smtp",
            smtp_host="",
            smtp_starttls=True,
            smtp_ssl=False,
        )


def test_production_rejects_smtp_ssl_and_starttls_together():
    with pytest.raises(ValidationError, match="cannot both"):
        Settings(
            _env_file=None,
            app_env="production",
            app_public_url="https://formnexa.example",
            secret_key="x" * 40,
            database_url=PROD_DB,
            email_mode="smtp",
            smtp_host="smtp.example",
            smtp_starttls=True,
            smtp_ssl=True,
        )


def test_production_accepts_unique_secret_and_database_password():
    settings = Settings(
        _env_file=None,
        app_env="production",
        app_public_url="https://formnexa.example",
        secret_key="a-unique-secret-key-" + "x" * 40,
        database_url=PROD_DB,
    )
    assert len(PROD_DB_PASSWORD) >= 16
    assert settings.secret_key.startswith("a-unique-secret-key-")
    assert settings.database_url.endswith("/formnexa")

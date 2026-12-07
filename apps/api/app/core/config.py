"""Application settings for FORMNEXA.

Configuration is read from environment variables and an optional ``.env``
file.  Production runs must provide their own ``SECRET_KEY`` and a
PostgreSQL connection with a non-default password; insecure defaults are
never silently accepted in production.
"""
from __future__ import annotations

import secrets
from typing import Any
from urllib.parse import urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_SECRETS = {
    "change-me-in-production",
    "change-me",
    "changeme",
    "secret",
    "your-secret-key",
    "change...tion",
}

_DEFAULT_DB_PASSWORDS = {
    "change-me",
    "changeme",
    "password",
    "postgres",
    "formnexa",
}

# Placeholders documented in .env.example.  They are rejected wherever
# they appear as a secret or database password, so a copy/paste mistake
# cannot silently start production with an insecure value.
_ENV_PLACEHOLDERS = {
    "change...only",
    "change...ring",
}

_PLACEHOLDER_SECRETS |= _ENV_PLACEHOLDERS
_DEFAULT_DB_PASSWORDS |= _ENV_PLACEHOLDERS

_ALLOWED_DB_SCHEMES = {
    "sqlite",
    "postgresql+psycopg",
    "postgresql+psycopg2",
    "postgresql",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "FORMNEXA"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # Sync SQLAlchemy URL (the app uses a synchronous engine).
    database_url: str = "sqlite:///./formnexa-dev.db"

    # Comma-separated allow-list.  Never use "*" in production.
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # No default: production must set it.  In development an ephemeral
    # key is generated so a local run never ships a shared secret.
    secret_key: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # PHASE 3+ (not used yet, but kept for the real configuration surface).
    meilisearch_url: str = "http://localhost:7700"
    meilisearch_key: str = ""

    @field_validator("app_env")
    @classmethod
    def _validate_env(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"development", "test", "staging", "production"}:
            raise ValueError(
                "APP_ENV must be one of: development, test, staging, production"
            )
        return value

    @field_validator("database_url")
    @classmethod
    def _validate_database_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in _ALLOWED_DB_SCHEMES:
            raise ValueError(
                "DATABASE_URL must use a supported scheme "
                "(sqlite, postgresql+psycopg, postgresql+psycopg2, postgresql)"
            )
        if parsed.scheme == "sqlite+aiosqlite":
            raise ValueError(
                "The application uses a synchronous SQLAlchemy engine; "
                "use sqlite:/// instead of sqlite+aiosqlite:/// "
            )
        return value

    @field_validator("access_token_expire_minutes")
    @classmethod
    def _validate_access_token_expire_minutes(cls, value: int) -> int:
        if value < 1:
            raise ValueError(
                "ACCESS_TOKEN_EXPIRE_MINUTES must be a positive integer"
            )
        return value

    @model_validator(mode="after")
    def _validate_environment(self) -> "Settings":
        # Staging is a production-like environment: it gets the same hard
        # guards as production.  Only development/test get the ephemeral
        # secret and the local SQLite fallback.
        if self.app_env in {"production", "staging"}:
            if not self.secret_key or self.secret_key.strip().lower() in _PLACEHOLDER_SECRETS:
                raise ValueError(
                    "SECRET_KEY must be set to a unique value in production"
                )
            if len(self.secret_key) < 32:
                raise ValueError(
                    "SECRET_KEY must be at least 32 characters in production"
                )
            if self.database_url.startswith("sqlite"):
                raise ValueError(
                    "SQLite is not allowed in production; set DATABASE_URL "
                    "to a PostgreSQL connection string"
                )
            password = urlparse(self.database_url).password or ""
            if not password or password.lower() in _DEFAULT_DB_PASSWORDS:
                raise ValueError(
                    "DATABASE_URL must use a unique database password in production/staging"
                )
            if len(password) < 16:
                raise ValueError(
                    "DATABASE_URL password must be at least 16 characters in production/staging"
                )
            if "*" in self.cors_origins:
                raise ValueError(
                    "CORS_ORIGINS must be an explicit allow-list in production"
                )
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        if not self.secret_key and self.app_env in {"development", "test"}:
            # Ephemeral development key: generated per process, never logged
            # or committed.  Production rejects an empty key above.
            object.__setattr__(self, "secret_key", secrets.token_urlsafe(48))


settings = Settings()
"""Application settings for FORMNEXA.

Configuration is read from environment variables and an optional ``.env``
file.  Production runs must provide their own ``SECRET_KEY`` and a
PostgreSQL connection with a non-default password; insecure defaults are
never silently accepted in production.
"""
from __future__ import annotations

import secrets
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from pydantic import Field, field_validator, model_validator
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
    google_client_id: str = ""
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    catalog_per_minute: int = Field(default=600, ge=1)
    media_per_minute: int = Field(default=120, ge=1)
    concurrent_media: int = Field(default=12, ge=1)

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

    # Public origin used in e-mail links.  Production must use https.
    app_public_url: str = "http://localhost:3000"

    # Project asset storage (metadata in PostgreSQL, bytes outside it).
    # The root must be outside the public web root.  Defaults are intentionally
    # configurable: FORMNEXA_ASSET_STORAGE_ROOT, FORMNEXA_ASSET_MAX_FILE_BYTES
    # and FORMNEXA_ASSET_MAX_ACCOUNT_BYTES.
    asset_storage_root: Path = Field(
        default=Path("storage/assets"),
        validation_alias="FORMNEXA_ASSET_STORAGE_ROOT",
    )
    asset_max_file_bytes: int = Field(
        default=50 * 1024 * 1024,
        validation_alias="FORMNEXA_ASSET_MAX_FILE_BYTES",
    )
    # Hard cap on the whole multipart request (including boundaries and
    # form fields), enforced before Starlette parses or buffers the body.
    asset_request_max_bytes: int | None = Field(
        default=None,
        validation_alias="FORMNEXA_ASSET_REQUEST_MAX_BYTES",
    )
    asset_max_account_bytes: int = Field(
        default=1024 * 1024 * 1024,
        validation_alias="FORMNEXA_ASSET_MAX_ACCOUNT_BYTES",
    )
    # PHASE 1.8B model file limits.  Model bytes count against the same account
    # quota as project assets, but each model upload has its own hard cap.
    model_max_file_bytes: int = Field(
        default=50 * 1024 * 1024,
        validation_alias="FORMNEXA_MODEL_MAX_FILE_BYTES",
    )

    # PHASE 1.9C malware scanning.  ClamAV runs as a separate service and the
    # API streams quarantine objects to it over the internal network.  The
    # limits below must cover the application upload limits and cap archive
    # expansion; ambiguous/limited clamd results are never clean.
    scanner_backend: str = Field(
        default="clamav",
        validation_alias="FORMNEXA_SCANNER_BACKEND",
    )
    clamav_host: str = Field(
        default="clamav",
        validation_alias="FORMNEXA_CLAMAV_HOST",
    )
    clamav_port: int = Field(
        default=3310,
        validation_alias="FORMNEXA_CLAMAV_PORT",
    )
    clamav_timeout_seconds: float = Field(
        default=120.0,
        validation_alias="FORMNEXA_CLAMAV_TIMEOUT_SECONDS",
    )
    clamav_max_file_size: int = Field(
        default=100 * 1024 * 1024,
        validation_alias="FORMNEXA_CLAMAV_MAX_FILE_SIZE",
    )
    clamav_max_scan_size: int = Field(
        default=200 * 1024 * 1024,
        validation_alias="FORMNEXA_CLAMAV_MAX_SCAN_SIZE",
    )
    clamav_max_scan_depth: int = Field(
        default=16,
        validation_alias="FORMNEXA_CLAMAV_MAX_SCAN_DEPTH",
    )
    # Async is the production default: uploads commit in quarantine and a
    # worker claims them with a lease, so API/scanner restarts and multiple
    # API workers are safe.  "sync" exists for tests and small deployments.
    scan_mode: str = Field(
        default="async",
        validation_alias="FORMNEXA_SCAN_MODE",
    )
    scan_worker_enabled: bool = Field(
        default=True,
        validation_alias="FORMNEXA_SCAN_WORKER_ENABLED",
    )
    scan_poll_interval_seconds: float = Field(
        default=1.0,
        validation_alias="FORMNEXA_SCAN_POLL_INTERVAL_SECONDS",
    )
    scan_lease_seconds: int = Field(
        default=300,
        validation_alias="FORMNEXA_SCAN_LEASE_SECONDS",
    )
    scan_max_attempts: int = Field(
        default=5,
        validation_alias="FORMNEXA_SCAN_MAX_ATTEMPTS",
    )

    # E-mail delivery.  "none" is a safe default but registration/reset
    # then fail with 503 instead of pretending a message was sent.
    email_mode: str = "none"  # none | console_file | smtp
    email_outbox_path: str = "/tmp/formnexa-emails.jsonl"
    email_from: str = "no-reply@formnexa.local"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = True
    smtp_ssl: bool = False

    # Session / token lifetimes (absolute and idle for sessions).
    session_idle_minutes: int = 60
    session_absolute_hours: int = 24 * 30
    email_verification_ttl_hours: int = 24
    password_reset_ttl_minutes: int = 60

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

    @field_validator("app_public_url")
    @classmethod
    def _validate_app_public_url(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("APP_PUBLIC_URL must be an absolute http(s) URL")
        if parsed.query or parsed.fragment:
            raise ValueError("APP_PUBLIC_URL must not contain a query or fragment")
        if parsed.path not in {"", "/"}:
            raise ValueError("APP_PUBLIC_URL must be an origin, not a path")
        if parsed.username or parsed.password:
            raise ValueError("APP_PUBLIC_URL must not contain credentials")
        return value

    @field_validator("email_mode")
    @classmethod
    def _validate_email_mode(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"none", "console_file", "smtp"}:
            raise ValueError(
                "EMAIL_MODE must be one of: none, console_file, smtp"
            )
        return value

    @field_validator("asset_max_file_bytes", "asset_max_account_bytes", "model_max_file_bytes")
    @classmethod
    def _validate_asset_limits(cls, value: int) -> int:
        if value < 1:
            raise ValueError("upload limits must be positive integers")
        return value

    @field_validator("asset_request_max_bytes")
    @classmethod
    def _validate_asset_request_limit_value(cls, value: int | None) -> int | None:
        if value is not None and value < 1:
            raise ValueError("asset_request_max_bytes must be a positive integer")
        return value

    @field_validator("scanner_backend")
    @classmethod
    def _validate_scanner_backend(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"clamav", "fake"}:
            raise ValueError("SCANNER_BACKEND must be 'clamav' or 'fake'")
        return value

    @field_validator("scan_mode")
    @classmethod
    def _validate_scan_mode(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"async", "sync"}:
            raise ValueError("SCAN_MODE must be 'async' or 'sync'")
        return value

    @field_validator(
        "clamav_timeout_seconds",
        "clamav_max_file_size",
        "clamav_max_scan_size",
        "clamav_max_scan_depth",
        "scan_poll_interval_seconds",
        "scan_lease_seconds",
        "scan_max_attempts",
    )
    @classmethod
    def _validate_scanner_limits(cls, value: float | int) -> float | int:
        if value < 1:
            raise ValueError("scanner limits must be positive")
        return int(value) if isinstance(value, int) else value

    @model_validator(mode="after")
    def _validate_scanner_limits_against_uploads(self) -> "Settings":
        if self.clamav_max_file_size < max(
            self.asset_max_file_bytes, self.model_max_file_bytes
        ):
            raise ValueError(
                "CLAMAV_MAX_FILE_SIZE must be at least the largest upload limit"
            )
        if self.clamav_max_scan_size < max(
            self.asset_max_file_bytes, self.model_max_file_bytes
        ):
            raise ValueError(
                "CLAMAV_MAX_SCAN_SIZE must be at least the largest upload limit"
            )
        if self.scan_lease_seconds < int(self.clamav_timeout_seconds) + 30:
            raise ValueError(
                "SCAN_LEASE_SECONDS must exceed the scanner timeout plus 30s"
            )
        return self

    @model_validator(mode="after")
    def _validate_asset_request_limit(self) -> "Settings":
        # Default to the file cap plus multipart overhead.  The middleware
        # reads this per request so tests can tighten it without rebuilding
        # the application.
        if self.asset_request_max_bytes is None:
            self.asset_request_max_bytes = self.asset_max_file_bytes + 1024 * 1024
        if self.asset_request_max_bytes < self.asset_max_file_bytes:
            raise ValueError(
                "asset_request_max_bytes must be at least asset_max_file_bytes"
            )
        return self

    @field_validator("asset_storage_root")
    @classmethod
    def _validate_asset_storage_root(cls, value: Path) -> Path:
        root = value.expanduser()
        if not str(root).strip() or root == Path("/"):
            raise ValueError("ASSET_STORAGE_ROOT must be a non-root directory")
        return root

    @field_validator("smtp_port")
    @classmethod
    def _validate_smtp_port(cls, value: int) -> int:
        if not 1 <= value <= 65535:
            raise ValueError("SMTP_PORT must be between 1 and 65535")
        return value

    @model_validator(mode="after")
    def _validate_smtp_tls_and_host(self) -> "Settings":
        if self.smtp_ssl and self.smtp_starttls:
            raise ValueError(
                "SMTP_SSL and SMTP_STARTTLS cannot both be enabled; choose one"
            )
        if self.email_mode == "smtp" and self.app_env in {"production", "staging"}:
            if not self.smtp_host:
                raise ValueError(
                    "SMTP_HOST is required when EMAIL_MODE=smtp in production/staging"
                )
            if not (self.smtp_ssl or self.smtp_starttls):
                raise ValueError(
                    "SMTP_SSL or SMTP_STARTTLS must be enabled when "
                    "EMAIL_MODE=smtp in production/staging"
                )
        return self

    @field_validator(
        "session_idle_minutes",
        "session_absolute_hours",
        "email_verification_ttl_hours",
        "password_reset_ttl_minutes",
    )
    @classmethod
    def _validate_positive_ttl(cls, value: int) -> int:
        if value < 1:
            raise ValueError("session/token lifetimes must be positive integers")
        return value

    @field_validator("smtp_host")
    @classmethod
    def _validate_smtp_host(cls, value: str) -> str:
        value = value.strip()
        if value and value.startswith(("http://", "https://")):
            raise ValueError("SMTP_HOST must be a host, not a URL")
        return value

    @model_validator(mode="after")
    def _validate_environment(self) -> "Settings":
        # Staging is a production-like environment: it gets the same hard
        # guards as production.  Only development/test get the ephemeral
        # secret and the local SQLite fallback.
        if self.app_env in {"production", "staging"}:
            if not self.app_public_url.startswith("https://"):
                raise ValueError(
                    "APP_PUBLIC_URL must use HTTPS in production/staging"
                )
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


def validate_email_startup() -> None:
    """Fail closed before serving in production/staging.

    ``EMAIL_MODE=none`` or ``console_file`` is acceptable only for local
    development/testing.  In production/staging it would leave verification
    and password reset unable to deliver real mail, so refuse to start rather
    than run with a sender that silently cannot deliver.
    """
    if settings.app_env not in {"production", "staging"}:
        return
    if settings.email_mode != "smtp":
        raise RuntimeError(
            "EMAIL_MODE=smtp is required in production/staging; "
            f"got {settings.email_mode!r}. Configure SMTP_HOST, SMTP_PORT and "
            "exactly one TLS transport before starting."
        )
    if not settings.smtp_host:
        raise RuntimeError("SMTP_HOST is required in production/staging")
    if not (settings.smtp_ssl or settings.smtp_starttls):
        raise RuntimeError(
            "Set SMTP_SSL=true with SMTP_STARTTLS=false, or "
            "SMTP_STARTTLS=true with SMTP_SSL=false."
        )


settings = Settings()
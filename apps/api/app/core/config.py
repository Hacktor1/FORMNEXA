from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "FORMNEXA"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # Database. PHASE 0 local dev: SQLite file (no server needed).
    # Docker Compose: set DATABASE_URL=postgresql+psycopg://...
    database_url: str = "sqlite:///./formnexa-dev.db"

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Search (PHASE 3+; Meilisearch)
    meilisearch_url: str = "http://localhost:7700"
    meilisearch_key: str = "masterkey"

    # Secrets (PHASE 5+)
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

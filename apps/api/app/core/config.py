"""Application settings loaded from environment variables / .env file.

Every setting can be overridden with the matching environment variable
(e.g. ``DATABASE_URL``, ``SECRET_KEY``). See ``.env.example`` at the
repository root for the full list used in deployment.
"""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central, typed application configuration."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Application -----------------------------------------------------
    APP_NAME: str = "ThunderFlow Business Automation API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"  # development | staging | production
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    LOG_LEVEL: str = "INFO"

    # --- Security / JWT --------------------------------------------------
    SECRET_KEY: str = Field(default="change-me-in-production", min_length=8)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    PASSWORD_ITERATIONS: int = 100_000  # PBKDF2 rounds for password hashing

    # --- Database --------------------------------------------------------
    # PostgreSQL in production: postgresql+psycopg2://user:pass@host:5432/thunderflow
    # Tests override this with an in-memory SQLite database.
    DATABASE_URL: str = "postgresql+psycopg2://thunderflow:thunderflow@localhost:5432/thunderflow"
    DB_ECHO: bool = False
    AUTO_CREATE_TABLES: bool = False  # use Alembic migrations in production
    SEED_ON_START: bool = False

    # --- CORS ------------------------------------------------------------
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # --- Rate limiting ----------------------------------------------------
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # --- Background work --------------------------------------------------
    REDIS_URL: str = "redis://localhost:6379/0"  # Celery broker + result backend

    # --- Email (SMTP) ------------------------------------------------------
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM: str = "no-reply@thunderflow.io"
    SMTP_USE_TLS: bool = True

    # --- Storage ------------------------------------------------------------
    STORAGE_DIR: str = "./data/storage"

    # --- Integrations --------------------------------------------------------
    GITHUB_TOKEN: str | None = None
    GOOGLE_CLIENT_ID: str | None = None
    GOOGLE_CLIENT_SECRET: str | None = None
    PAYMENT_API_URL: str | None = None
    WEBHOOK_SECRET: str = "thunderflow-webhook-secret"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """Allow comma-separated origins in addition to a JSON list."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor — import ``settings`` from this module."""
    return Settings()


settings = get_settings()

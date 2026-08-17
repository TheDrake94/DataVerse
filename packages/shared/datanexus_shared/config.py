"""Centralized application settings.

All configuration comes from environment variables (12-factor).
Every service (api, worker) loads the same Settings class; unused
sections are simply ignored by the consumer.
"""

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, PostgresDsn, RedisDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    LOCAL = "local"
    DEVELOPMENT = "development"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class AppSettings(BaseSettings):
    """Top-level application settings."""

    model_config = SettingsConfigDict(
        env_prefix="DNG_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── General ────────────────────────────────────────────
    environment: Environment = Environment.LOCAL
    app_name: str = "datanexus-graph"
    api_v1_prefix: str = "/api/v1"
    debug: bool = False

    # ── PostgreSQL ─────────────────────────────────────────
    postgres_dsn: PostgresDsn = Field(
        default=PostgresDsn("postgresql+asyncpg://datanexus:datanexus@localhost:5432/datanexus"),
        description="Async SQLAlchemy DSN (asyncpg driver).",
    )
    postgres_pool_size: int = 10
    postgres_max_overflow: int = 20
    postgres_pool_timeout_s: int = 30

    # ── Redis ──────────────────────────────────────────────
    redis_dsn: RedisDsn = Field(default=RedisDsn("redis://localhost:6379/0"))

    # ── Auth (OIDC) ────────────────────────────────────────
    auth_enabled: bool = True
    oidc_issuer: str = ""
    oidc_audience: str = "datanexus-api"
    oidc_jwks_url: str = ""
    oidc_jwks_cache_ttl_s: int = 3600
    # Dev-only symmetric secret; used only when oidc_issuer is empty
    # and environment is local/test. Never valid in production.
    dev_jwt_secret: SecretStr = SecretStr("dev-secret-do-not-use-in-production")

    # ── Observability ──────────────────────────────────────
    log_level: str = "INFO"
    log_json: bool = True
    otel_enabled: bool = False
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"

    # ── HTTP hardening ─────────────────────────────────────
    cors_allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    request_timeout_s: int = 60
    max_upload_size_mb: int = 200

    @property
    def is_production(self) -> bool:
        return self.environment == Environment.PRODUCTION

    def validate_for_environment(self) -> None:
        """Fail fast when a production instance is misconfigured."""
        if self.is_production:
            if not self.auth_enabled:
                msg = "auth_enabled must be true in production"
                raise ValueError(msg)
            if not self.oidc_issuer:
                msg = "oidc_issuer is required in production"
                raise ValueError(msg)
            if self.debug:
                msg = "debug must be false in production"
                raise ValueError(msg)


@lru_cache
def get_settings() -> AppSettings:
    """Cached settings accessor used as FastAPI dependency."""
    settings = AppSettings()
    settings.validate_for_environment()
    return settings

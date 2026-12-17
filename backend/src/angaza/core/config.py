"""Application settings with a production secret-guard (M1).

Docs: IMPLEMENTATION_PLAN.md M1 item 2 ("settings (production secret-guard)").
The guard refuses the documented dev presets when ANGAZA_ENV=production.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_JWT_PRESETS = frozenset(
    {
        "dev-only-secret-change-me-0123456789abcdef",
        "changeme",
        "secret",
        "",
    }
)


class Settings(BaseSettings):
    """Typed configuration; every value overridable by env (ANGAZA_*)."""

    model_config = SettingsConfigDict(
        env_prefix="ANGAZA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- environment ---
    env: str = "dev"
    log_level: str = "info"

    # --- database ---
    db_host: str = "localhost"
    db_port: int = 5432
    db_user: str = "angaza"
    db_password: SecretStr = SecretStr("angaza-dev-only")
    db_name: str = "angaza"

    # --- redis (dev service; no feature dependency in M1) ---
    redis_url: str = "redis://localhost:6379/0"

    # --- auth (IDENTITY_DESIGN.md §3) ---
    jwt_secret: SecretStr = SecretStr("dev-only-secret-change-me-0123456789abcdef")
    access_token_minutes: int = 15  # staff access TTL (15 min)
    refresh_token_days: int = 14  # refresh sliding window
    guest_token_ttl_minutes: int = 240  # rolling guest TTL (default 240)
    guest_token_hard_cap_hours: int = 24  # hard cap 24 h
    session_ticket_ttl_minutes: int = 10  # reserved (P4); config exists now

    # --- app ---
    cors_origins: str = "http://localhost:5173"
    rate_limit_enabled: bool = True

    @field_validator("env")
    @classmethod
    def _lower(cls, v: str) -> str:
        return v.strip().lower()

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @property
    def database_url(self) -> str:
        """Async URL (asyncpg). Socket dirs use ?host=/dir query form."""
        pw = self.db_password.get_secret_value()
        if self.db_host.startswith("/"):
            return f"postgresql+asyncpg://{self.db_user}:{pw}@/{self.db_name}?host={self.db_host}"
        return (
            f"postgresql+asyncpg://{self.db_user}:{pw}@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def database_url_sync(self) -> str:
        """Alembic URL. Unix-socket dirs (pgserver dev) use ?host=/dir."""
        pw = self.db_password.get_secret_value()
        host = self.db_host
        if host.startswith("/"):
            return f"postgresql+psycopg://{self.db_user}:{pw}@/{self.db_name}?host={host}"
        return f"postgresql+psycopg://{self.db_user}:{pw}@{host}:{self.db_port}/{self.db_name}"

    def enforce_secret_guard(self) -> None:
        """Refuse weak/dev JWT secrets in production (fail fast at boot)."""
        if self.is_production:
            if self.jwt_secret.get_secret_value() in _DEV_JWT_PRESETS:
                raise RuntimeError(
                    "ANGAZA_JWT_SECRET must be a strong unique value in "
                    "production (secret guard: dev preset refused)"
                )
            if len(self.jwt_secret.get_secret_value()) < 32:
                raise RuntimeError("ANGAZA_JWT_SECRET must be >= 32 chars in production")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.enforce_secret_guard()
    return settings

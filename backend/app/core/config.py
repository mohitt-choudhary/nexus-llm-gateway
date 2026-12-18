from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="NEXUS", description="Gateway application name")
    app_version: str = Field(default="0.1.0", description="Gateway semantic version")
    environment: Literal["development", "staging", "production"] = Field(
        default="development"
    )
    debug: bool = Field(default=False, description="Must remain False in production")

    # Server
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000, ge=1, le=65535)

    # CORS
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    # Database (PostgreSQL async)
    database_url: str | None = Field(
        default=None,
        description="Async SQLAlchemy URL, e.g. postgresql+asyncpg://user:pass@host:5432/db",
    )

    # Redis (integration-ready for Phase 2+)
    redis_url: str | None = Field(
        default=None,
        description="Redis connection URL, e.g. redis://localhost:6379/0",
    )

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO"
    )

    # LLM Providers
    gemini_api_key: str | None = Field(default=None)
    openai_api_key: str | None = Field(default=None)
    groq_api_key: str | None = Field(default=None)

    gemini_default_model: str = Field(default="gemini-2.5-flash")
    openai_default_model: str = Field(default="gpt-4o-mini")
    groq_default_model: str = Field(default="llama-3.3-70b-versatile")

    provider_timeout_seconds: float = Field(default=30.0, gt=0.0, le=300.0)

    # Retry & Fallback
    max_retry_attempts: int = Field(default=2, ge=0, le=10)
    retry_base_delay_seconds: float = Field(default=0.25, ge=0.0, le=30.0)
    retry_max_delay_seconds: float = Field(default=4.0, ge=0.0, le=60.0)
    total_request_deadline_seconds: float = Field(default=60.0, gt=0.0, le=600.0)

    # Caching & Rate Limiting
    cache_enabled: bool = Field(default=True)
    default_cache_ttl_seconds: int = Field(default=300, ge=1, le=86400)
    default_rate_limit_rpm: int = Field(default=60, ge=1, le=100000)
    default_daily_quota: int = Field(default=1000, ge=1, le=10000000)
    rate_limit_fail_open: bool = Field(default=False)
    admin_api_key: str | None = Field(default=None)

    # Observability
    otel_enabled: bool = Field(default=False)
    otel_exporter_otlp_endpoint: str | None = Field(default=None)
    metrics_enabled: bool = Field(default=True)
    metrics_auth_required: bool = Field(default=False)

    @field_validator("debug")
    @classmethod
    def prevent_debug_in_production(cls, v: bool, info) -> bool:
        if v and info.data.get("environment") == "production":
            raise ValueError("debug must be False when environment is production")
        return v

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            origins = [origin.strip() for origin in v.split(",") if origin.strip()]
        elif isinstance(v, list):
            origins = [str(origin).strip() for origin in v if str(origin).strip()]
        else:
            raise ValueError("cors_origins must be a comma-separated string or list of strings")

        for origin in origins:
            if origin != "*" and not origin.startswith(("http://", "https://")):
                raise ValueError(
                    f"Invalid CORS origin '{origin}': must start with http://, https://, or be '*'"
                )
        return origins


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()

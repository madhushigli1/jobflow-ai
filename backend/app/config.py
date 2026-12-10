from functools import lru_cache
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://jobflow:jobflow@localhost:5432/jobflow"
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret: SecretStr = SecretStr("dev-only-secret-change-me-in-production-please")
    jwt_algorithm: str = "HS256"
    session_ttl_hours: int = 24 * 7
    cookie_name: str = "jobflow_session"

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    anthropic_api_key: SecretStr | None = None
    ai_model: str = "claude-opus-5-5"
    ai_effort: Literal["low", "medium", "high"] = "low"
    ai_timeout_seconds: float = 45.0
    ai_requests_per_hour: int = 20

    auth_attempts_per_minute: int = 10
    demo_accounts_per_hour: int = 10
    demo_account_ttl_hours: int = 24

    sentry_dsn: str | None = None
    otel_exporter_otlp_endpoint: str | None = None

    @field_validator("database_url")
    @classmethod
    def use_asyncpg(cls, url: str) -> str:
        parts = urlsplit(url)
        scheme = (
            "postgresql+asyncpg" if parts.scheme in {"postgres", "postgresql"} else parts.scheme
        )
        params = []
        for key, value in parse_qsl(parts.query):
            if key == "sslmode":
                params.append(("ssl", value))
            elif key != "channel_binding":
                params.append((key, value))
        return urlunsplit(parts._replace(scheme=scheme, query=urlencode(params)))

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def ai_enabled(self) -> bool:
        return self.anthropic_api_key is not None and bool(
            self.anthropic_api_key.get_secret_value()
        )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.is_production and "dev-only" in settings.jwt_secret.get_secret_value():
        raise RuntimeError("JWT_SECRET must be set in production")
    return settings

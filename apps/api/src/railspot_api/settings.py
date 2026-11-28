"""Runtime configuration loaded from ``RAILSPOT_``-prefixed environment variables."""

from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

type Environment = Literal["development", "test", "staging", "production"]
type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

DATABASE_URL_SCHEME = "postgresql+asyncpg://"


class Settings(BaseSettings):
    """Immutable application settings.

    Every field can be overridden through an environment variable named after it with the
    ``RAILSPOT_`` prefix (for example ``RAILSPOT_LOG_LEVEL``). Settings are never read from
    files implicitly: the process environment is the single source of configuration.
    """

    model_config = SettingsConfigDict(env_prefix="RAILSPOT_", frozen=True)

    environment: Environment = "development"
    log_level: LogLevel = "INFO"
    release_version: str = Field(
        default="unreleased",
        # Restricted alphabet: the value is echoed in responses and logs, so it must not be
        # able to carry control characters or markup.
        pattern=r"^[0-9A-Za-z][0-9A-Za-z.+_-]{0,63}$",
        description="Release version of the running build, injected by the release pipeline.",
    )
    database_url: SecretStr | None = Field(
        default=None,
        description=(
            "PostgreSQL connection URL (postgresql+asyncpg://user:password@host:port/database). "
            "Without it the API still starts, and database-backed resources report 503."
        ),
    )
    database_statement_timeout_ms: int = Field(
        default=5_000,
        ge=100,
        le=60_000,
        description="Longest a single API query may run, in milliseconds.",
    )

    @field_validator("database_url")
    @classmethod
    def _require_asyncpg_url(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and not value.get_secret_value().startswith(DATABASE_URL_SCHEME):
            message = f"database_url must start with {DATABASE_URL_SCHEME}"
            raise ValueError(message)
        return value

    @property
    def api_docs_enabled(self) -> bool:
        """Whether the interactive documentation and the raw OpenAPI document are served."""
        return self.environment != "production"

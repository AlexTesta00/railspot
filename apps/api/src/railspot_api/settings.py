"""Runtime configuration loaded from ``RAILSPOT_``-prefixed environment variables."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

type Environment = Literal["development", "test", "staging", "production"]
type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

DATABASE_URL_SCHEME = "postgresql+asyncpg://"
_SLUG = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


class LiveFeedSettings(BaseModel):
    """A live feed to read once the source registry enables its source (provider contract).

    Feeds that need credentials are not supported yet: each source documents its own scheme, to be
    implemented with its adapter.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    source: str = Field(pattern=_SLUG, description="Registry id of the live source.")
    timetable: str = Field(
        pattern=_SLUG, description="Registry id of the timetable whose runs the feed updates."
    )
    format: Literal["gtfs-realtime"] = Field(description="Format of the feed.")
    url: str = Field(
        pattern=r"^https://\S+$",
        max_length=2_048,
        description="HTTPS URL of the feed; its host is the only one RailSpot contacts for it.",
    )
    refresh_every_s: int = Field(
        ge=10, le=3_600, description="Seconds between reads, as the source's terms allow."
    )
    current_for_s: int = Field(
        ge=1, le=3_600, description="Seconds the source's data stay current."
    )
    kept_for_s: int = Field(
        ge=1, le=86_400, description="Seconds RailSpot may keep the source's data."
    )

    @model_validator(mode="after")
    def _current_within_kept(self) -> Self:
        if self.current_for_s > self.kept_for_s:
            message = "current_for_s must not exceed kept_for_s"
            raise ValueError(message)
        return self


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

    client_address_header: str | None = Field(
        default=None,
        pattern=r"^[A-Za-z][A-Za-z0-9-]{0,63}$",
        description=(
            "Request header that carries the client address, set by a reverse proxy that "
            "overwrites it (NGINX sets X-Real-IP); without it, the peer address of the "
            "connection. Used only to limit reports per client, in memory (D-0061)."
        ),
    )
    live_feeds: tuple[LiveFeedSettings, ...] = Field(
        default=(),
        description=(
            "Live feeds as a JSON list; none by default. A feed is read only while the source "
            "registry enables its source, which needs a written authorization."
        ),
    )

    @field_validator("live_feeds")
    @classmethod
    def _one_feed_per_source_and_timetable(
        cls, value: tuple[LiveFeedSettings, ...]
    ) -> tuple[LiveFeedSettings, ...]:
        for attribute in ("source", "timetable"):
            names = [getattr(feed, attribute) for feed in value]
            if len(names) != len(set(names)):
                message = f"each live feed needs its own {attribute}"
                raise ValueError(message)
        return value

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

"""The PostgreSQL database: engine lifecycle and readiness (ADR-0011)."""

from dataclasses import dataclass
from typing import Self

from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError, ProgrammingError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
lazy from alembic.config import Config

from railspot_api.application.status import DependencyState
from railspot_api.infrastructure.migrations import alembic_config

APPLICATION_NAME = "railspot-api"
CONNECT_TIMEOUT_SECONDS = 5.0


@dataclass(frozen=True, slots=True)
class Readiness:
    """Outcome of a readiness check, with the schema revisions involved."""

    state: DependencyState
    expected_revision: str | None = None
    current_revision: str | None = None


def expected_revision(config: Config | None = None) -> str | None:
    """The head revision of the migrations shipped with this build."""
    return ScriptDirectory.from_config(config or alembic_config()).get_current_head()


class Database:
    """The database of one process, reached through a single pooled async engine.

    Creating it opens no connection: the API starts even when the database is down, and every
    query reports the failure instead.
    """

    def __init__(self, engine: AsyncEngine) -> None:
        """Wrap an existing engine (tests and the factory below)."""
        self._engine = engine

    @classmethod
    def connect(cls, url: str, *, statement_timeout_ms: int) -> Self:
        """Build the engine for ``url``, with connection and statement timeouts.

        Args:
            url: SQLAlchemy URL with the ``postgresql+asyncpg`` scheme.
            statement_timeout_ms: Server-side limit for every statement, in milliseconds.
        """
        engine = create_async_engine(
            url,
            pool_pre_ping=True,
            connect_args={
                "timeout": CONNECT_TIMEOUT_SECONDS,
                "server_settings": {
                    "application_name": APPLICATION_NAME,
                    "statement_timeout": str(statement_timeout_ms),
                },
            },
        )
        return cls(engine)

    @property
    def engine(self) -> AsyncEngine:
        """The underlying engine."""
        return self._engine

    async def readiness(self, expected: str | None) -> Readiness:
        """Check that the database answers and carries the schema revision of this build."""
        try:
            async with self._engine.connect() as connection:
                current = (
                    await connection.execute(text("SELECT version_num FROM alembic_version"))
                ).scalar_one_or_none()
        except ProgrammingError:
            # The version table does not exist: the schema was never migrated.
            return Readiness(DependencyState.NOT_MIGRATED, expected, None)
        except OperationalError, DBAPIError, OSError:
            return Readiness(DependencyState.UNREACHABLE, expected, None)
        state = DependencyState.READY if current == expected else DependencyState.NOT_MIGRATED
        return Readiness(state, expected, current)

    async def state(self, expected: str | None) -> DependencyState:
        """The readiness state alone, for the readiness probe."""
        return (await self.readiness(expected)).state

    async def dispose(self) -> None:
        """Close every pooled connection."""
        await self._engine.dispose()

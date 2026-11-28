"""Readiness against a real PostgreSQL/PostGIS database (skipped without one, see conftest)."""

from http import HTTPStatus

import pytest
from alembic import command
from anyio import to_thread
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

from railspot_api.application.status import DependencyState
from railspot_api.infrastructure.database import Database, expected_revision
from railspot_api.infrastructure.migrations import alembic_config
from railspot_api.main import create_app
from railspot_api.settings import Settings


@pytest.mark.anyio
async def test_a_migrated_database_is_ready(migrated_database: str) -> None:
    database = Database.connect(migrated_database, statement_timeout_ms=1_000)
    try:
        readiness = await database.readiness(expected_revision())
    finally:
        await database.dispose()

    assert readiness.state is DependencyState.READY
    assert readiness.current_revision == readiness.expected_revision == expected_revision()


@pytest.mark.anyio
async def test_an_unmigrated_database_is_not_ready(migrated_database: str) -> None:
    config = alembic_config(migrated_database)
    # Alembic runs its own event loop, so it cannot run on the loop of an async test.
    await to_thread.run_sync(command.downgrade, config, "base")
    database = Database.connect(migrated_database, statement_timeout_ms=1_000)
    try:
        assert await database.state(expected_revision()) is DependencyState.NOT_MIGRATED
    finally:
        await database.dispose()
        await to_thread.run_sync(command.upgrade, config, "head")


@pytest.mark.anyio
async def test_an_unreachable_database_is_reported(migrated_database: str) -> None:
    unreachable = make_url(migrated_database).set(host="127.0.0.1", port=1)
    database = Database.connect(
        unreachable.render_as_string(hide_password=False), statement_timeout_ms=1_000
    )
    try:
        assert await database.state(expected_revision()) is DependencyState.UNREACHABLE
    finally:
        await database.dispose()


def test_the_api_reports_ready_with_a_migrated_database(migrated_database: str) -> None:
    settings = Settings(environment="test", database_url=migrated_database)  # type: ignore[arg-type] # pydantic converts str to SecretStr.

    with TestClient(create_app(settings)) as client:
        response = client.get("/ready")

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"status": "ready", "database": "ready"}

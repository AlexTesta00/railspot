"""Shared fixtures for the RailSpot API test suite."""

import asyncio
import logging
import os
import zipfile
lazy from collections.abc import AsyncIterator, Callable, Iterator
lazy from pathlib import Path

import hypothesis
import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from railspot_api.infrastructure.migrations import alembic_config
from railspot_api.infrastructure.schema import metadata
from railspot_api.main import create_app
from railspot_api.settings import Settings

# Read before the autouse fixture below hides every RAILSPOT_* variable from the tests.
TEST_DATABASE_URL = os.environ.get("RAILSPOT_TEST_DATABASE_URL")
TEST_DATABASE_REQUIRED = os.environ.get("RAILSPOT_TEST_DATABASE_REQUIRED") == "true"


@pytest.fixture(autouse=True)
def _isolate_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep ``RAILSPOT_*`` variables of the developer's shell out of every test."""
    for name in list(os.environ):
        if name.startswith("RAILSPOT_"):
            monkeypatch.delenv(name)


@pytest.fixture
def restore_logging() -> Iterator[None]:
    """Snapshot the process-wide logging configuration and restore it after the test."""
    loggers = [
        logging.getLogger(name) for name in ("", "uvicorn", "uvicorn.error", "uvicorn.access")
    ]
    snapshot = [
        (logger, logger.level, list(logger.handlers), logger.propagate) for logger in loggers
    ]
    yield
    for logger, level, handlers, propagate in snapshot:
        logger.setLevel(level)
        logger.handlers[:] = handlers
        logger.propagate = propagate


@pytest.fixture
def settings() -> Settings:
    """Deterministic settings for an application under test."""
    return Settings(environment="test", log_level="INFO", release_version="1.2.3")


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    """HTTP client bound to an application built from :func:`settings`."""
    with TestClient(create_app(settings)) as test_client:
        yield test_client


# Property-based tests: no per-example deadline (shared CI runners are slow and noisy), and a
# reproduction blob printed on failure.
hypothesis.settings.register_profile("railspot", deadline=None, print_blob=True)
hypothesis.settings.load_profile("railspot")


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    """Run asynchronous tests on asyncio, the event loop of the production server."""
    return "asyncio"


@pytest.fixture(scope="session")
def database_url() -> str:
    """URL of the disposable test database; database tests are skipped without it.

    CI sets ``RAILSPOT_TEST_DATABASE_REQUIRED=true``, which turns the skip into a failure.
    """
    if TEST_DATABASE_URL is None:
        reason = (
            "database tests need RAILSPOT_TEST_DATABASE_URL "
            "(start one with: docker compose up --detach --wait db)"
        )
        if TEST_DATABASE_REQUIRED:
            pytest.fail(reason)
        pytest.skip(reason)
    return TEST_DATABASE_URL


@pytest.fixture(scope="session")
def migrated_database(database_url: str) -> str:
    """The test database, emptied and migrated to the head revision once per session."""
    config = alembic_config(database_url)
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    return database_url


async def _truncate(url: str) -> None:
    engine = create_async_engine(url)
    try:
        async with engine.begin() as connection:
            tables = ", ".join(table.name for table in metadata.sorted_tables)
            await connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    finally:
        await engine.dispose()


@pytest.fixture
def clean_database(migrated_database: str) -> Iterator[str]:
    """The migrated test database, with every application table empty before and after."""
    asyncio.run(_truncate(migrated_database))
    yield migrated_database
    asyncio.run(_truncate(migrated_database))


@pytest.fixture
async def database_engine(clean_database: str) -> AsyncIterator[AsyncEngine]:
    """An engine on the clean test database, disposed after the test."""
    engine = create_async_engine(clean_database)
    yield engine
    await engine.dispose()


GTFS_BASE: dict[str, str] = {
    "agency.txt": (
        "agency_id,agency_name,agency_url,agency_timezone\n"
        "1,Synthetic Rail,https://example.org,Europe/Rome\n"
    ),
    "stops.txt": (
        "stop_id,stop_name,stop_lat,stop_lon\n"
        "S1,Alpha,45.4858786,9.2042617\n"
        "S2,Beta,45.5,9.3\n"
        "S3,Gamma,,\n"
    ),
    "routes.txt": (
        "route_id,agency_id,route_short_name,route_long_name,route_type\n"
        "R1,1,R1,Alpha - Gamma,2\n"
        "B1,1,B1,Replacement bus,3\n"
    ),
    "trips.txt": (
        "route_id,service_id,trip_id,trip_headsign,trip_short_name\n"
        "R1,WEEKDAYS,T1,Gamma,02612\n"
        "R1,WEEKDAYS,T2,Alpha,\n"
        "B1,EXTRA,T3,Gamma,1001A\n"
    ),
    "stop_times.txt": (
        "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
        "T1,,23:50:00,S1,1\n"
        "T1,24:10:00,24:12:00,S2,2\n"
        "T1,24:40:00,,S3,3\n"
        "T2,,08:00:00,S3,1\n"
        "T2,08:30:00,,S1,2\n"
        "T3,,09:00:00,S1,1\n"
        "T3,09:45:00,,S3,2\n"
    ),
    "calendar.txt": (
        "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
        "WEEKDAYS,1,1,1,1,1,0,0,20991130,20991213\n"
    ),
    "calendar_dates.txt": (
        "service_id,date,exception_type\n"
        "WEEKDAYS,20991208,2\n"
        "WEEKDAYS,20991212,1\n"
        "EXTRA,20991201,1\n"
    ),
}
"""A small synthetic GTFS feed in 2099, so that it never expires while the tests are in use."""


@pytest.fixture
def gtfs_base() -> dict[str, str]:
    """The files of the synthetic feed, to be changed by a test."""
    return dict(GTFS_BASE)


@pytest.fixture
def write_gtfs(tmp_path: Path) -> Callable[[dict[str, str | None]], Path]:
    """Write a synthetic GTFS archive; ``None`` leaves a file out."""

    def write(files: dict[str, str | None]) -> Path:
        path = tmp_path / "feed.zip"
        with zipfile.ZipFile(path, "w") as archive:
            for name, content in files.items():
                if content is not None:
                    archive.writestr(name, content)
        return path

    return write

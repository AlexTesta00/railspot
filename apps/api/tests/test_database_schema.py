"""The migrations against a real PostgreSQL/PostGIS database (skipped without one, see conftest)."""

import warnings
lazy from collections.abc import AsyncIterator

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from anyio import to_thread
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError, SAWarning
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
lazy from sqlalchemy.engine import Connection

from railspot_api.infrastructure.migrations import alembic_config
from railspot_api.infrastructure.schema import metadata

pytestmark = pytest.mark.anyio

TABLES = {
    "data_sources",
    "stations",
    "coverage_entries",
    "coverage_entry_sources",
    "timetable_feeds",
    "timetable_agencies",
    "timetable_stops",
    "timetable_routes",
    "timetable_trips",
    "timetable_service_dates",
    "timetable_stop_times",
}
SOURCE = """
    INSERT INTO data_sources (id, name, licence_name, commercial_reuse, authorization_status,
        enabled, reviewed_on, entry)
    VALUES ('openstreetmap', 'OpenStreetMap', 'ODbL', 'allowed-with-conditions', :authorization,
        :enabled, '2026-11-28', '{}')
"""


@pytest.fixture
async def engine(migrated_database: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(migrated_database)
    yield engine
    async with engine.begin() as connection:
        await connection.execute(text(f"TRUNCATE {', '.join(sorted(TABLES))} CASCADE"))
    await engine.dispose()


def _differences(connection: Connection) -> list[object]:
    with warnings.catch_warnings():
        # Reflection does not know the PostGIS types, so column types are not compared.
        warnings.filterwarnings("ignore", "Did not recognize type 'geography'", SAWarning)
        context = MigrationContext.configure(
            connection,
            opts={
                "compare_type": False,
                # PostGIS owns spatial_ref_sys and Alembic owns alembic_version.
                "include_name": lambda name, kind, _: kind != "table" or name in TABLES,
            },
        )
        return list(compare_metadata(context, metadata))


def _tables(connection: Connection) -> set[str]:
    return set(inspect(connection).get_table_names()) & TABLES


async def test_migrations_create_what_the_schema_module_describes(engine: AsyncEngine) -> None:
    async with engine.connect() as connection:
        assert await connection.run_sync(_differences) == []


async def test_migrations_can_be_reverted_and_reapplied(
    engine: AsyncEngine, migrated_database: str
) -> None:
    config = alembic_config(migrated_database)
    try:
        # Alembic runs its own event loop, so it cannot run on the loop of an async test.
        await to_thread.run_sync(command.downgrade, config, "base")
        async with engine.connect() as connection:
            assert await connection.run_sync(_tables) == set()
    finally:
        await to_thread.run_sync(command.upgrade, config, "head")
    async with engine.connect() as connection:
        assert await connection.run_sync(_tables) == TABLES


async def test_an_enabled_source_needs_an_authorization(engine: AsyncEngine) -> None:
    async with engine.begin() as connection:
        await connection.execute(text(SOURCE), {"authorization": "not-required", "enabled": True})
    with pytest.raises(IntegrityError, match="data_sources_enabled_needs_authorization"):
        async with engine.begin() as connection:
            await connection.execute(
                text(SOURCE.replace("'openstreetmap', 'OpenStreetMap'", "'rfi', 'RFI'")),
                {"authorization": "required-not-obtained", "enabled": True},
            )


VALUE_WITHOUT_PROVENANCE = """
    INSERT INTO stations (id, pilot, name, location_unknown_reason, osm_id_unknown_reason,
        uic_code_unknown_reason, rinf_id_unknown_reason)
    VALUES ('rimini', true, 'Rimini', 'x', 'x', 'x', 'x')
"""
VALUE_AND_REASON = """
    INSERT INTO stations (id, pilot, name, name_provenance, name_unknown_reason,
        location_unknown_reason, osm_id_unknown_reason, uic_code_unknown_reason,
        rinf_id_unknown_reason)
    VALUES ('rimini', true, 'Rimini', '{"source": "openstreetmap"}', 'contradiction',
        'x', 'x', 'x', 'x')
"""
NEITHER = """
    INSERT INTO stations (id, pilot, location_unknown_reason, osm_id_unknown_reason,
        uic_code_unknown_reason, rinf_id_unknown_reason)
    VALUES ('rimini', true, 'x', 'x', 'x', 'x')
"""


@pytest.mark.parametrize(
    "statement",
    [VALUE_WITHOUT_PROVENANCE, VALUE_AND_REASON, NEITHER],
    ids=["value-without-provenance", "value-and-reason", "neither"],
)
async def test_stations_store_only_sourced_values(engine: AsyncEngine, statement: str) -> None:
    with pytest.raises(IntegrityError, match="stations_name_is_sourced"):
        async with engine.begin() as connection:
            await connection.execute(text(statement))

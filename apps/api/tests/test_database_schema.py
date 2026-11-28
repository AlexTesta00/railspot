"""The migrations against a real PostgreSQL/PostGIS database (skipped without one, see conftest)."""

import warnings

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from anyio import to_thread
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError, SAWarning
lazy from sqlalchemy.engine import Connection
lazy from sqlalchemy.ext.asyncio import AsyncEngine

from railspot_api.infrastructure.migrations import alembic_config
from railspot_api.infrastructure.schema import metadata

pytestmark = pytest.mark.anyio

TABLES = set(metadata.tables)
SOURCE = """
    INSERT INTO data_sources (id, name, licence_name, commercial_reuse, authorization_status,
        enabled, reviewed_on, entry)
    VALUES ('openstreetmap', 'OpenStreetMap', 'ODbL', 'allowed-with-conditions', :authorization,
        :enabled, '2026-11-28', '{}')
"""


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


async def test_migrations_create_what_the_schema_module_describes(
    database_engine: AsyncEngine,
) -> None:
    async with database_engine.connect() as connection:
        assert await connection.run_sync(_differences) == []


async def test_migrations_can_be_reverted_and_reapplied(
    database_engine: AsyncEngine, migrated_database: str
) -> None:
    config = alembic_config(migrated_database)
    try:
        # Alembic runs its own event loop, so it cannot run on the loop of an async test.
        await to_thread.run_sync(command.downgrade, config, "base")
        async with database_engine.connect() as connection:
            assert await connection.run_sync(_tables) == set()
    finally:
        await to_thread.run_sync(command.upgrade, config, "head")
    async with database_engine.connect() as connection:
        assert await connection.run_sync(_tables) == TABLES


async def test_an_enabled_source_needs_an_authorization(database_engine: AsyncEngine) -> None:
    async with database_engine.begin() as connection:
        await connection.execute(text(SOURCE), {"authorization": "not-required", "enabled": True})
    with pytest.raises(IntegrityError, match="data_sources_enabled_needs_authorization"):
        async with database_engine.begin() as connection:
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
async def test_stations_store_only_sourced_values(
    database_engine: AsyncEngine, statement: str
) -> None:
    with pytest.raises(IntegrityError, match="stations_name_is_sourced"):
        async with database_engine.begin() as connection:
            await connection.execute(text(statement))

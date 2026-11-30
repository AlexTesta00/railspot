"""Reference imports against a real PostgreSQL/PostGIS database (skipped without one)."""

import dataclasses
from pathlib import Path

import pytest
from sqlalchemy import func, select, text
lazy from sqlalchemy.ext.asyncio import AsyncEngine

from railspot_api.infrastructure.reference_files import ReferenceData, read_reference_data
from railspot_api.infrastructure.reference_store import ReferenceStore, ReferenceStoreError
from railspot_api.infrastructure.repositories import SqlSourceRepository
from railspot_api.infrastructure.schema import (
    coverage_entry_sources,
    data_sources,
    rolling_stock_types,
    stations,
)

pytestmark = pytest.mark.anyio

REPOSITORY_DATA = Path(__file__).resolve().parents[4] / "data"


async def _count(engine: AsyncEngine, table: object) -> int:
    async with engine.connect() as connection:
        return (await connection.execute(select(func.count()).select_from(table))).scalar_one()  # type: ignore[arg-type] # Tables are selectable.


@pytest.fixture
def reference_data() -> ReferenceData:
    return read_reference_data(REPOSITORY_DATA)


async def test_reference_data_is_imported_and_reimported_identically(
    database_engine: AsyncEngine, reference_data: ReferenceData
) -> None:
    store = ReferenceStore(database_engine)

    first = await store.replace(reference_data)
    second = await store.replace(reference_data)

    assert first == second
    assert (first.sources, first.stations, first.coverage_entries) == (27, 8, 48)
    assert first.rolling_stock_types == 7
    async with database_engine.connect() as connection:
        etr610 = (
            (
                await connection.execute(
                    select(rolling_stock_types).where(rolling_stock_types.c.id == "etr-610")
                )
            )
            .mappings()
            .one()
        )
    assert etr610["length_m"] == 187.4
    assert etr610["cars"] is None
    assert "door positions" in etr610["cars_unknown_reason"]
    assert await _count(database_engine, coverage_entry_sources) == sum(
        len(entry.sources) for entry in reference_data.coverage.entries
    )
    async with database_engine.connect() as connection:
        row = (
            await connection.execute(
                select(
                    stations.c.location, stations.c.uic_code_provenance, stations.c.search_key
                ).where(stations.c.id == "rimini")
            )
        ).one()
    assert (row.location.lat, row.location.lon) == (44.0639662, 12.5738207)
    assert row.uic_code_provenance["validation"] == "conflicting"
    assert row.search_key == "rimini"


async def test_removed_entries_are_deleted(
    database_engine: AsyncEngine, reference_data: ReferenceData
) -> None:
    store = ReferenceStore(database_engine)
    await store.replace(reference_data)
    kept = tuple(station for station in reference_data.stations if station.id != "rimini")
    coverage = dataclasses.replace(
        reference_data.coverage,
        entries=tuple(e for e in reference_data.coverage.entries if e.station != "rimini"),
    )

    await store.replace(dataclasses.replace(reference_data, stations=kept, coverage=coverage))

    assert await _count(database_engine, stations) == 7


async def test_a_source_with_a_timetable_cannot_be_removed(
    database_engine: AsyncEngine, reference_data: ReferenceData
) -> None:
    store = ReferenceStore(database_engine)
    await store.replace(reference_data)
    async with database_engine.begin() as connection:
        await connection.execute(
            text(
                "INSERT INTO timetable_feeds (source_id, sha256, retrieved_at, "
                "first_service_date, last_service_date) VALUES ('trenord-gtfs', :sha, now(), "
                "'2026-07-26', '2026-12-12')"
            ),
            {"sha": "0" * 64},
        )
    registry = dataclasses.replace(
        reference_data.registry,
        sources=tuple(s for s in reference_data.registry.sources if s.id != "trenord-gtfs"),
    )
    coverage = dataclasses.replace(
        reference_data.coverage,
        entries=tuple(
            e for e in reference_data.coverage.entries if "trenord-gtfs" not in e.sources
        ),
    )

    with pytest.raises(ReferenceStoreError, match="refused the reference data"):
        await store.replace(
            dataclasses.replace(reference_data, registry=registry, coverage=coverage)
        )

    assert await _count(database_engine, data_sources) == 27


async def test_the_registry_says_which_sources_adapters_may_read(
    database_engine: AsyncEngine, reference_data: ReferenceData
) -> None:
    await ReferenceStore(database_engine).replace(reference_data)
    sources = SqlSourceRepository(database_engine)

    assert await sources.enabled("trenord-gtfs")
    assert not await sources.enabled("trenord-e015"), "live sources wait for an authorization"
    assert not await sources.enabled("no-such-source")

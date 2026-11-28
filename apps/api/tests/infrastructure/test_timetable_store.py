"""Timetable imports against a real PostgreSQL/PostGIS database (skipped without one)."""

from datetime import UTC, datetime
from pathlib import Path
lazy from collections.abc import Callable

import pytest
from sqlalchemy import func, select
lazy from sqlalchemy.ext.asyncio import AsyncEngine

from railspot_api.domain.geo import GeoPoint
from railspot_api.infrastructure.gtfs import read_gtfs
from railspot_api.infrastructure.reference_files import read_reference_data
from railspot_api.infrastructure.reference_store import ReferenceStore
from railspot_api.infrastructure.schema import (
    timetable_feeds,
    timetable_stops,
    timetable_trip_numbers,
)
from railspot_api.infrastructure.timetable_store import (
    SourceReader,
    TimetableStore,
    TimetableSummary,
)

pytestmark = pytest.mark.anyio

REPOSITORY_DATA = Path(__file__).resolve().parents[4] / "data"
RETRIEVED = datetime(2026, 11, 28, 21, 54, tzinfo=UTC)


@pytest.fixture
async def registry(database_engine: AsyncEngine) -> AsyncEngine:
    await ReferenceStore(database_engine).replace(read_reference_data(REPOSITORY_DATA))
    return database_engine


async def test_a_timetable_replaces_the_previous_one(
    registry: AsyncEngine,
    write_gtfs: Callable[[dict[str, str | None]], Path],
    gtfs_base: dict[str, str | None],
) -> None:
    feed = read_gtfs(write_gtfs(gtfs_base), "trenord-gtfs")
    store = TimetableStore(registry)

    first = await store.replace("trenord-gtfs", feed, RETRIEVED)
    second = await store.replace("trenord-gtfs", feed, RETRIEVED)

    assert first == second == TimetableSummary(2, 5, len(feed.service_dates))
    async with registry.connect() as connection:
        feeds = (
            await connection.execute(select(func.count()).select_from(timetable_feeds))
        ).scalar_one()
        numbers = (
            (await connection.execute(select(timetable_trip_numbers.c.number))).scalars().all()
        )
        locations = dict(
            (
                await connection.execute(
                    select(timetable_stops.c.stop_id, timetable_stops.c.location)
                )
            ).all()
        )
    assert feeds == 1
    assert sorted(numbers) == ["1001A", "2612"]
    assert locations == {
        "S1": GeoPoint(45.4858786, 9.2042617),
        "S2": GeoPoint(45.5, 9.3),
        "S3": None,
    }


async def test_registry_entries_are_read_back(registry: AsyncEngine) -> None:
    reader = SourceReader(registry)

    assert await reader.get("trenord-gtfs") == read_reference_data(REPOSITORY_DATA).registry.get(
        "trenord-gtfs"
    )
    assert await reader.get("missing") is None

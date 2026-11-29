"""Timetable imports against a real PostgreSQL/PostGIS database (skipped without one)."""

from datetime import UTC, date, datetime
from pathlib import Path
lazy from collections.abc import Callable

import pytest
from sqlalchemy import func, select
lazy from sqlalchemy.ext.asyncio import AsyncEngine

from railspot_api.domain.geo import GeoPoint
from railspot_api.domain.service_time import ServiceTime
from railspot_api.infrastructure.gtfs import read_gtfs
from railspot_api.infrastructure.reference_files import read_reference_data
from railspot_api.infrastructure.reference_store import ReferenceStore
from railspot_api.infrastructure.repositories import SqlTimetableRepository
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


async def test_departures_are_found_by_stop_date_and_time(
    registry: AsyncEngine,
    write_gtfs: Callable[[dict[str, str | None]], Path],
    gtfs_base: dict[str, str | None],
) -> None:
    await TimetableStore(registry).replace(
        "trenord-gtfs", read_gtfs(write_gtfs(gtfs_base), "trenord-gtfs"), RETRIEVED
    )
    repository = SqlTimetableRepository(registry)
    tuesday = date(2099, 12, 1)

    bus = await repository.departures(
        {"S1"}, tuesday, ServiceTime.parse("08:30:00"), ServiceTime.parse("09:30:00")
    )
    late = await repository.departures(
        {"S2"}, tuesday, ServiceTime.parse("24:00:00"), ServiceTime.parse("24:30:00")
    )
    none = await repository.departures(
        {"S1"}, tuesday, ServiceTime.parse("10:00:00"), ServiceTime.parse("11:00:00")
    )

    assert [run.trip.numbers for run in bus] == [("1001A",)]
    assert [run.trip.numbers for run in late] == [("2612",)]
    assert [stop.stop_id for stop in late[0].trip.stops] == ["S1", "S2", "S3"]
    assert none == []

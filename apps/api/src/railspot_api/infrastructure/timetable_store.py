"""Write a validated timetable into the database, replacing the source's previous one."""

from dataclasses import dataclass
from typing import Protocol, cast
lazy from collections.abc import Iterable, Sequence
lazy from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
lazy from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from railspot_api.infrastructure.reference_files import source_from_json
from railspot_api.infrastructure.schema import (
    data_sources,
    timetable_agencies,
    timetable_feeds,
    timetable_routes,
    timetable_stops,
)
lazy from railspot_api.domain.sources import DataSource
lazy from railspot_api.infrastructure.gtfs import GtfsFeed


class _CopyConnection(Protocol):
    """The part of an asyncpg connection used for bulk loads (binary ``COPY``)."""

    async def copy_records_to_table(
        self, table_name: str, *, records: Iterable[tuple[object, ...]], columns: Sequence[str]
    ) -> str: ...


@dataclass(frozen=True, slots=True)
class TimetableSummary:
    """What an import wrote."""

    trips: int
    stop_times: int
    service_dates: int


class SourceReader:
    """Reads registry entries back from the database."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Read through ``engine``."""
        self._engine = engine

    async def get(self, source_id: str) -> DataSource | None:
        """The registry entry with ``source_id``, as imported, or ``None``."""
        async with self._engine.connect() as connection:
            entry = (
                await connection.execute(
                    select(data_sources.c.entry).where(data_sources.c.id == source_id)
                )
            ).scalar_one_or_none()
        return None if entry is None else source_from_json(entry, "/entry")


class TimetableStore:
    """Replaces the timetable of one source, all or nothing."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Write through ``engine``."""
        self._engine = engine

    async def replace(
        self, source_id: str, feed: GtfsFeed, retrieved_at: datetime
    ) -> TimetableSummary:
        """Make ``feed`` the timetable of ``source_id``, deleting the previous one."""
        async with self._engine.begin() as connection:
            await connection.execute(
                delete(timetable_feeds).where(timetable_feeds.c.source_id == source_id)
            )
            feed_id = (
                await connection.execute(
                    insert(timetable_feeds)
                    .values(
                        source_id=source_id,
                        sha256=feed.sha256,
                        retrieved_at=retrieved_at,
                        first_service_date=feed.first_service_date,
                        last_service_date=feed.last_service_date,
                    )
                    .returning(timetable_feeds.c.id)
                )
            ).scalar_one()
            await self._insert_small_tables(connection, feed_id, feed)
            await self._copy_large_tables(connection, feed_id, feed)
        return TimetableSummary(
            trips=len(feed.trips),
            stop_times=len(feed.stop_times),
            service_dates=len(feed.service_dates),
        )

    @staticmethod
    async def _insert_small_tables(
        connection: AsyncConnection, feed_id: int, feed: GtfsFeed
    ) -> None:
        await connection.execute(
            insert(timetable_agencies),
            [
                {
                    "feed_id": feed_id,
                    "agency_id": agency.agency_id,
                    "name": agency.name,
                    "timezone": agency.timezone,
                }
                for agency in feed.agencies
            ],
        )
        # Stops carry geography values, which binary COPY cannot encode: they are few anyway.
        await connection.execute(
            insert(timetable_stops),
            [
                {
                    "feed_id": feed_id,
                    "stop_id": stop.stop_id,
                    "name": stop.name,
                    "location": stop.location,
                }
                for stop in feed.stops
            ],
        )
        await connection.execute(
            insert(timetable_routes),
            [
                {
                    "feed_id": feed_id,
                    "route_id": route.route_id,
                    "agency_id": route.agency_id,
                    "short_name": route.short_name,
                    "long_name": route.long_name,
                    "mode": route.mode.value,
                }
                for route in feed.routes
            ],
        )

    @staticmethod
    async def _copy_large_tables(connection: AsyncConnection, feed_id: int, feed: GtfsFeed) -> None:
        raw = await connection.get_raw_connection()
        driver = cast("_CopyConnection", raw.driver_connection)
        await driver.copy_records_to_table(
            "timetable_trips",
            records=(
                (
                    feed_id,
                    trip.trip_id,
                    trip.route_id,
                    trip.service_id,
                    trip.published_number,
                    trip.headsign,
                )
                for trip in feed.trips
            ),
            columns=(
                "feed_id",
                "trip_id",
                "route_id",
                "service_id",
                "published_number",
                "headsign",
            ),
        )
        await driver.copy_records_to_table(
            "timetable_trip_numbers",
            records=(
                (feed_id, trip.trip_id, number) for trip in feed.trips for number in trip.numbers
            ),
            columns=("feed_id", "trip_id", "number"),
        )
        await driver.copy_records_to_table(
            "timetable_service_dates",
            records=((feed_id, service, day) for service, day in feed.service_dates),
            columns=("feed_id", "service_id", "service_date"),
        )
        await driver.copy_records_to_table(
            "timetable_stop_times",
            records=(
                (
                    feed_id,
                    stop_time.trip_id,
                    stop_time.stop_sequence,
                    stop_time.stop_id,
                    stop_time.arrival_seconds,
                    stop_time.departure_seconds,
                )
                for stop_time in feed.stop_times
            ),
            columns=(
                "feed_id",
                "trip_id",
                "stop_sequence",
                "stop_id",
                "arrival_seconds",
                "departure_seconds",
            ),
        )

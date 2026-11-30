"""SQL implementations of the read ports of the application layer."""

from collections import defaultdict
from contextlib import contextmanager
from typing import Any
from zoneinfo import ZoneInfo
lazy from collections.abc import Callable, Collection, Iterable, Iterator
lazy from datetime import date

from sqlalchemy import bindparam, func, select, tuple_
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.exc import InterfaceError, OperationalError
lazy from sqlalchemy.engine import Row, RowMapping
lazy from sqlalchemy.ext.asyncio import AsyncEngine

from railspot_api.application.catalogue import Attribution, StationMatch
from railspot_api.application.display import DISPLAYABLE_AUTHORIZATIONS, DisplayPolicy
from railspot_api.application.errors import UnavailableError
from railspot_api.application.timetable import ScheduledRun, Timetable
from railspot_api.domain.coverage import CoverageEntry, CoverageRegister, CoverageStatus, Dimension
from railspot_api.domain.provenance import Known, Sourced, Unknown
from railspot_api.domain.rolling_stock import UnitType
from railspot_api.domain.service_time import ServiceTime
from railspot_api.domain.stations import Station, StationIdentifiers
from railspot_api.domain.timetable import Mode, ScheduledStop, ScheduledTrip
from railspot_api.infrastructure.json_codec import geometry_from_json, provenance_from_json
from railspot_api.infrastructure.layout_codec import layout_from_json
from railspot_api.infrastructure.schema import (
    GeographyPoint,
    coverage_entries,
    coverage_entry_sources,
    data_sources,
    osm_station_layouts,
    rolling_stock_types,
    stations,
    timetable_agencies,
    timetable_feeds,
    timetable_routes,
    timetable_service_dates,
    timetable_stop_times,
    timetable_stops,
    timetable_trip_numbers,
    timetable_trips,
)
lazy from railspot_api.application.catalogue import StationQuery
lazy from railspot_api.domain.station_layout import StationLayout


@contextmanager
def _database_errors() -> Iterator[None]:
    """Report connection failures and timeouts as an unavailable dependency."""
    try:
        yield
    except (OperationalError, InterfaceError, OSError, TimeoutError) as error:
        message = "the database is unavailable"
        raise UnavailableError(message) from error


def _like_pattern(key: str) -> str:
    """A ``LIKE`` pattern that matches ``key`` anywhere, with its wildcards escaped."""
    escaped = key.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _sourced(row: RowMapping, name: str, parse: Callable[[Any], Any] | None = None) -> Sourced[Any]:
    reason = row[f"{name}_unknown_reason"]
    if reason is not None:
        return Unknown(reason)
    value = row[name] if parse is None else parse(row[name])
    return Known(value, provenance_from_json(row[f"{name}_provenance"], f"/{name}_provenance"))


def _unit_type(row: RowMapping) -> UnitType:
    return UnitType(
        id=row["id"],
        name=_sourced(row, "name"),
        length=_sourced(row, "length_m"),
        car_count=_sourced(row, "car_count"),
        cars=_sourced(row, "cars", lambda cars: geometry_from_json(cars, "/cars")),
        wikidata=_sourced(row, "wikidata_id"),
    )


def _station(row: RowMapping) -> Station:
    return Station(
        id=row["id"],
        pilot=row["pilot"],
        name=_sourced(row, "name"),
        location=_sourced(row, "location"),
        identifiers=StationIdentifiers(
            osm=_sourced(row, "osm_id"),
            uic=_sourced(row, "uic_code"),
            rinf=_sourced(row, "rinf_id"),
        ),
    )


class SqlStationRepository:
    """The station catalogue in PostgreSQL/PostGIS."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Read through ``engine``."""
        self._engine = engine

    async def search(self, query: StationQuery) -> list[StationMatch]:
        """Stations whose name contains the query, within the radius of the point, nearest first."""
        statement = select(stations)
        if query.key is not None:
            statement = statement.where(
                stations.c.search_key.like(_like_pattern(query.key), escape="\\")
            )
        if query.near is not None:
            point = bindparam("near", query.near, type_=GeographyPoint())
            distance = func.ST_Distance(stations.c.location, point)
            statement = (
                statement.add_columns(distance.label("distance_m"))
                .where(func.ST_DWithin(stations.c.location, point, query.radius_m))
                .order_by(distance)
            )
        statement = statement.order_by(stations.c.search_key, stations.c.id).limit(query.limit)
        with _database_errors():
            async with self._engine.connect() as connection:
                rows = (await connection.execute(statement)).mappings().all()
        return [
            StationMatch(_station(row), row["distance_m"] if query.near is not None else None)
            for row in rows
        ]

    async def get(self, station_id: str) -> Station | None:
        """The station with ``station_id``."""
        with _database_errors():
            async with self._engine.connect() as connection:
                row = (
                    (await connection.execute(select(stations).where(stations.c.id == station_id)))
                    .mappings()
                    .one_or_none()
                )
        return None if row is None else _station(row)


class SqlRollingStockRepository:
    """The rolling-stock catalogue in PostgreSQL."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Read through ``engine``."""
        self._engine = engine

    async def list_types(self) -> list[UnitType]:
        """Every type, by id."""
        with _database_errors():
            async with self._engine.connect() as connection:
                rows = (
                    (
                        await connection.execute(
                            select(rolling_stock_types).order_by(rolling_stock_types.c.id)
                        )
                    )
                    .mappings()
                    .all()
                )
        return [_unit_type(row) for row in rows]

    async def get_type(self, type_id: str) -> UnitType | None:
        """The type with ``type_id``."""
        statement = select(rolling_stock_types).where(rolling_stock_types.c.id == type_id)
        with _database_errors():
            async with self._engine.connect() as connection:
                row = (await connection.execute(statement)).mappings().one_or_none()
        return None if row is None else _unit_type(row)


class SqlStationLayoutRepository:
    """The OpenStreetMap layer of station layouts in PostgreSQL (D-0041)."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Read through ``engine``."""
        self._engine = engine

    async def layout(self, station_id: str) -> StationLayout | None:
        """The imported layout of ``station_id``, if any."""
        statement = select(osm_station_layouts.c.layout).where(
            osm_station_layouts.c.station_id == station_id
        )
        with _database_errors():
            async with self._engine.connect() as connection:
                document = (await connection.execute(statement)).scalar_one_or_none()
        return None if document is None else layout_from_json(document, f"/{station_id}")


class SqlCoverageRepository:
    """The coverage register in PostgreSQL."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Read through ``engine``."""
        self._engine = engine

    async def register(self, station_id: str | None) -> CoverageRegister | None:
        """Entries of one station or of all, in station and dimension order."""
        sources = (
            select(
                func.array_agg(
                    aggregate_order_by(
                        coverage_entry_sources.c.source_id, coverage_entry_sources.c.position
                    )
                )
            )
            .where(
                coverage_entry_sources.c.station_id == coverage_entries.c.station_id,
                coverage_entry_sources.c.dimension == coverage_entries.c.dimension,
            )
            .scalar_subquery()
        )
        statement = select(coverage_entries, sources.label("sources")).order_by(
            coverage_entries.c.station_id, coverage_entries.c.dimension
        )
        if station_id is not None:
            statement = statement.where(coverage_entries.c.station_id == station_id)
        with _database_errors():
            async with self._engine.connect() as connection:
                rows = (await connection.execute(statement)).mappings().all()
                as_of = (
                    await connection.execute(select(func.max(coverage_entries.c.as_of)))
                ).scalar()
        if as_of is None:
            return None
        return CoverageRegister(
            as_of,
            tuple(
                CoverageEntry(
                    station=row["station_id"],
                    dimension=Dimension(row["dimension"]),
                    status=CoverageStatus(row["status"]),
                    sources=tuple(row["sources"] or ()),
                    note=row["note"],
                )
                for row in rows
            ),
        )


class SqlSourceRepository:
    """Attribution texts and authorizations of the source registry."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Read through ``engine``."""
        self._engine = engine

    async def attributions(self, source_ids: Iterable[str]) -> list[Attribution]:
        """Attributions required by ``source_ids``, ordered by source id."""
        ids = sorted(set(source_ids))
        if not ids:
            return []
        statement = (
            select(
                data_sources.c.id,
                data_sources.c.attribution,
                data_sources.c.licence_name,
                data_sources.c.licence_url,
            )
            .where(data_sources.c.id.in_(ids), data_sources.c.attribution.is_not(None))
            .order_by(data_sources.c.id)
        )
        with _database_errors():
            async with self._engine.connect() as connection:
                rows = (await connection.execute(statement)).all()
        return [
            Attribution(row.id, row.attribution, row.licence_name, row.licence_url) for row in rows
        ]

    async def display_policy(self) -> DisplayPolicy:
        """The sources whose authorization lets RailSpot show their values."""
        statement = select(data_sources.c.id).where(
            data_sources.c.authorization_status.in_(
                [authorization.value for authorization in DISPLAYABLE_AUTHORIZATIONS]
            )
        )
        with _database_errors():
            async with self._engine.connect() as connection:
                ids = (await connection.execute(statement)).scalars().all()
        return DisplayPolicy(frozenset(ids))

    async def enabled(self, source_id: str) -> bool:
        """Whether the registry enables ``source_id``; an unknown source is not enabled."""
        statement = select(data_sources.c.enabled).where(data_sources.c.id == source_id)
        with _database_errors():
            async with self._engine.connect() as connection:
                enabled = (await connection.execute(statement)).scalar_one_or_none()
        return enabled is True


def _timetable(row: Row[Any]) -> Timetable:
    return Timetable(
        source=row.source_id,
        retrieved_at=row.retrieved_at,
        first_service_date=row.first_service_date,
        last_service_date=row.last_service_date,
        timezone=ZoneInfo(row.timezone),
    )


class SqlTimetableRepository:
    """The imported timetables in PostgreSQL."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Read through ``engine``."""
        self._engine = engine

    @staticmethod
    def _timetables_query() -> Any:  # noqa: ANN401 # A SQLAlchemy select of several columns.
        timezone = (
            select(func.min(timetable_agencies.c.timezone))
            .where(timetable_agencies.c.feed_id == timetable_feeds.c.id)
            .scalar_subquery()
        )
        return select(
            timetable_feeds.c.id,
            timetable_feeds.c.source_id,
            timetable_feeds.c.retrieved_at,
            timetable_feeds.c.first_service_date,
            timetable_feeds.c.last_service_date,
            timezone.label("timezone"),
        )

    async def timetables(self) -> list[Timetable]:
        """Every imported timetable, by source id."""
        with _database_errors():
            async with self._engine.connect() as connection:
                rows = (
                    await connection.execute(
                        self._timetables_query().order_by(timetable_feeds.c.source_id)
                    )
                ).all()
        return [_timetable(row) for row in rows]

    @staticmethod
    def _trips(service_date: date) -> Any:  # noqa: ANN401 # A SQLAlchemy select of several columns.
        """Trips running on ``service_date``, with their route and operator."""
        return (
            select(
                timetable_trips.c.feed_id,
                timetable_trips.c.trip_id,
                timetable_trips.c.headsign,
                timetable_routes.c.short_name,
                timetable_routes.c.mode,
                timetable_agencies.c.name.label("operator"),
            )
            .join(
                timetable_service_dates,
                (timetable_service_dates.c.feed_id == timetable_trips.c.feed_id)
                & (timetable_service_dates.c.service_id == timetable_trips.c.service_id),
            )
            .join(
                timetable_routes,
                (timetable_routes.c.feed_id == timetable_trips.c.feed_id)
                & (timetable_routes.c.route_id == timetable_trips.c.route_id),
            )
            .join(
                timetable_agencies,
                (timetable_agencies.c.feed_id == timetable_routes.c.feed_id)
                & (timetable_agencies.c.agency_id == timetable_routes.c.agency_id),
            )
            .where(timetable_service_dates.c.service_date == service_date)
            .order_by(timetable_trips.c.feed_id, timetable_trips.c.trip_id)
        )

    async def scheduled_runs(self, number: str, service_date: date) -> list[ScheduledRun]:
        """Trips with ``number`` running on ``service_date``, with their stops."""
        numbered = (
            select(timetable_trip_numbers.c.trip_id)
            .where(
                timetable_trip_numbers.c.feed_id == timetable_trips.c.feed_id,
                timetable_trip_numbers.c.trip_id == timetable_trips.c.trip_id,
                timetable_trip_numbers.c.number == number,
            )
            .exists()
        )
        return await self._runs(self._trips(service_date).where(numbered))

    async def departures(
        self,
        stop_ids: Collection[str],
        service_date: date,
        earliest: ServiceTime,
        latest: ServiceTime,
    ) -> list[ScheduledRun]:
        """Trips running on ``service_date`` that leave one of ``stop_ids`` between two times."""
        leaving = (
            select(timetable_stop_times.c.trip_id)
            .where(
                timetable_stop_times.c.feed_id == timetable_trips.c.feed_id,
                timetable_stop_times.c.trip_id == timetable_trips.c.trip_id,
                timetable_stop_times.c.stop_id.in_(sorted(stop_ids)),
                timetable_stop_times.c.departure_seconds.between(earliest.seconds, latest.seconds),
            )
            .exists()
        )
        return await self._runs(self._trips(service_date).where(leaving))

    async def _runs(self, trips: Any) -> list[ScheduledRun]:  # noqa: ANN401 # A SQLAlchemy select.
        """The trips selected by ``trips``, with their numbers, stops and timetables."""
        with _database_errors():
            async with self._engine.connect() as connection:
                found = (await connection.execute(trips)).all()
                if not found:
                    return []
                keys = [(row.feed_id, row.trip_id) for row in found]
                feeds = {
                    row.id: _timetable(row)
                    for row in await connection.execute(
                        self._timetables_query().where(
                            timetable_feeds.c.id.in_({feed_id for feed_id, _ in keys})
                        )
                    )
                }
                numbers = await connection.execute(
                    select(
                        timetable_trip_numbers.c.feed_id,
                        timetable_trip_numbers.c.trip_id,
                        timetable_trip_numbers.c.number,
                    )
                    .where(
                        tuple_(
                            timetable_trip_numbers.c.feed_id, timetable_trip_numbers.c.trip_id
                        ).in_(keys)
                    )
                    .order_by(timetable_trip_numbers.c.number)
                )
                stops = await connection.execute(
                    select(
                        timetable_stop_times.c.feed_id,
                        timetable_stop_times.c.trip_id,
                        timetable_stop_times.c.stop_sequence,
                        timetable_stop_times.c.stop_id,
                        timetable_stops.c.name,
                        timetable_stops.c.location,
                        timetable_stop_times.c.arrival_seconds,
                        timetable_stop_times.c.departure_seconds,
                    )
                    .join(
                        timetable_stops,
                        (timetable_stops.c.feed_id == timetable_stop_times.c.feed_id)
                        & (timetable_stops.c.stop_id == timetable_stop_times.c.stop_id),
                    )
                    .where(
                        tuple_(timetable_stop_times.c.feed_id, timetable_stop_times.c.trip_id).in_(
                            keys
                        )
                    )
                    .order_by(timetable_stop_times.c.stop_sequence)
                )
                numbers_by_trip: defaultdict[tuple[int, str], list[str]] = defaultdict(list)
                for number_row in numbers:
                    numbers_by_trip[number_row.feed_id, number_row.trip_id].append(
                        number_row.number
                    )
                stops_by_trip: defaultdict[tuple[int, str], list[ScheduledStop]] = defaultdict(list)
                for stop_row in stops:
                    stops_by_trip[stop_row.feed_id, stop_row.trip_id].append(
                        ScheduledStop(
                            sequence=stop_row.stop_sequence,
                            stop_id=stop_row.stop_id,
                            stop_name=stop_row.name,
                            location=stop_row.location,
                            arrival=None
                            if stop_row.arrival_seconds is None
                            else ServiceTime(stop_row.arrival_seconds),
                            departure=None
                            if stop_row.departure_seconds is None
                            else ServiceTime(stop_row.departure_seconds),
                        )
                    )
        return [
            ScheduledRun(
                ScheduledTrip(
                    trip_id=row.trip_id,
                    operator=row.operator,
                    numbers=tuple(numbers_by_trip[row.feed_id, row.trip_id]),
                    mode=Mode(row.mode),
                    route=row.short_name,
                    headsign=row.headsign,
                    stops=tuple(stops_by_trip[row.feed_id, row.trip_id]),
                ),
                feeds[row.feed_id],
            )
            for row in found
        ]


class UnconfiguredDatabase:
    """Stands in for every repository when no database is configured; each read says so."""

    @staticmethod
    def _unavailable() -> UnavailableError:
        return UnavailableError("no database is configured")

    async def search(self, query: StationQuery) -> list[StationMatch]:
        """Report the missing database."""
        del query
        raise self._unavailable()

    async def get(self, station_id: str) -> Station | None:
        """Report the missing database."""
        del station_id
        raise self._unavailable()

    async def register(self, station_id: str | None) -> CoverageRegister | None:
        """Report the missing database."""
        del station_id
        raise self._unavailable()

    async def attributions(self, source_ids: Iterable[str]) -> list[Attribution]:
        """Report the missing database."""
        del source_ids
        raise self._unavailable()

    async def timetables(self) -> list[Timetable]:
        """Report the missing database."""
        raise self._unavailable()

    async def display_policy(self) -> DisplayPolicy:
        """Report the missing database."""
        raise self._unavailable()

    async def enabled(self, source_id: str) -> bool:
        """Report the missing database."""
        del source_id
        raise self._unavailable()

    async def list_types(self) -> list[UnitType]:
        """Report the missing database."""
        raise self._unavailable()

    async def get_type(self, type_id: str) -> UnitType | None:
        """Report the missing database."""
        del type_id
        raise self._unavailable()

    async def scheduled_runs(self, number: str, service_date: date) -> list[ScheduledRun]:
        """Report the missing database."""
        del number, service_date
        raise self._unavailable()

    async def layout(self, station_id: str) -> StationLayout | None:
        """Report the missing database."""
        del station_id
        raise self._unavailable()

    async def departures(
        self,
        stop_ids: Collection[str],
        service_date: date,
        earliest: ServiceTime,
        latest: ServiceTime,
    ) -> list[ScheduledRun]:
        """Report the missing database."""
        del stop_ids, service_date, earliest, latest
        raise self._unavailable()

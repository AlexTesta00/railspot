"""Read a GTFS Schedule file into records ready for the database (GTFS Schedule reference).

Only what RailSpot uses is read: agencies, stops, routes, trips, stop times and service calendars.
Every row is checked; any malformed row rejects the whole file with its name and line, because a
partially trusted timetable is worse than none (provider contract §6). Trips without a usable
public number cannot be looked up and are counted, not imported.
"""

import csv
import hashlib
import io
import re
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
lazy from collections.abc import Callable, Iterator
lazy from pathlib import Path

from railspot_api.domain.calendar import Weekday, WeeklyPattern, active_dates
from railspot_api.domain.errors import DomainError
from railspot_api.domain.geo import GeoPoint
from railspot_api.domain.service_time import ServiceTime
from railspot_api.domain.timetable import (
    Mode,
    ScheduledStop,
    ScheduledTrip,
    normalise_train_number,
)

# Limits against corrupt or hostile archives (the file is never extracted to disk).
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
MAX_MEMBER_BYTES = 1024 * 1024 * 1024
REQUIRED_FILES = ("agency.txt", "stops.txt", "routes.txt", "trips.txt", "stop_times.txt")
SINGLE_AGENCY = ""
"""Key of the only agency of a feed that gives it no ``agency_id`` (GTFS allows it)."""

_WEEKDAY_COLUMNS = (
    ("monday", Weekday.MONDAY),
    ("tuesday", Weekday.TUESDAY),
    ("wednesday", Weekday.WEDNESDAY),
    ("thursday", Weekday.THURSDAY),
    ("friday", Weekday.FRIDAY),
    ("saturday", Weekday.SATURDAY),
    ("sunday", Weekday.SUNDAY),
)
_TRENORD_NUMBER = re.compile(r"(?P<line>[A-Za-z0-9_]+) - (?P<number>[0-9A-Za-z]{1,10})")
_RAIL_TYPES = frozenset({2, *range(100, 200)})
_BUS_TYPES = frozenset({3, *range(200, 300), *range(700, 800)})


class GtfsError(ValueError):
    """The file is not a usable GTFS timetable; the message names the file and the line."""


@dataclass(frozen=True, slots=True)
class Agency:
    """An operator of the feed."""

    agency_id: str
    name: str
    timezone: str


@dataclass(frozen=True, slots=True)
class Stop:
    """A stop or platform of the feed."""

    stop_id: str
    name: str
    location: GeoPoint | None


@dataclass(frozen=True, slots=True)
class Route:
    """A line of the feed."""

    route_id: str
    agency_id: str
    short_name: str | None
    long_name: str | None
    mode: Mode


@dataclass(frozen=True, slots=True)
class Trip:
    """A trip with its public numbers."""

    trip_id: str
    route_id: str
    service_id: str
    numbers: tuple[str, ...]
    published_number: str
    headsign: str | None


@dataclass(frozen=True, slots=True)
class StopTime:
    """One stop of a trip, with times in seconds since the service-day reference."""

    trip_id: str
    stop_sequence: int
    stop_id: str
    arrival_seconds: int | None
    departure_seconds: int | None


@dataclass(frozen=True, slots=True)
class GtfsFeed:
    """A validated timetable, ready to be stored."""

    sha256: str
    agencies: tuple[Agency, ...]
    stops: tuple[Stop, ...]
    routes: tuple[Route, ...]
    trips: tuple[Trip, ...]
    stop_times: tuple[StopTime, ...]
    service_dates: tuple[tuple[str, date], ...]
    first_service_date: date
    last_service_date: date
    skipped_trips: int
    """Trips left out because they have no usable public number."""


def _single_number(published: str) -> tuple[str, ...]:
    return (normalise_train_number(published),)


def _trenord_numbers(published: str) -> tuple[str, ...]:
    """Trenord writes ``<line> - <number>`` for trains (``RE_80 - 2551``), a bare code otherwise."""
    match = _TRENORD_NUMBER.fullmatch(published)
    return _single_number(match["number"] if match else published)


def _star_separated_numbers(published: str) -> tuple[str, ...]:
    """Trains changing number on the way are published as ``18389*18390``."""
    return tuple(normalise_train_number(part) for part in published.split("*"))


NUMBERING: dict[str, Callable[[str], tuple[str, ...]]] = {
    "trenord-gtfs": _trenord_numbers,
    "toscana-trenitalia-gtfs": _star_separated_numbers,
}
"""How each source writes public train numbers in ``trip_short_name`` (observed formats, see the
source study); other sources use the field as the number itself."""


def public_numbers(source_id: str, published: str) -> tuple[str, ...]:
    """The normalised public numbers of a trip, read with the rule of its source.

    Raises:
        DomainError: if the field holds no valid train number.
    """
    return NUMBERING.get(source_id, _single_number)(published)


def mode_of(route_type: int) -> Mode:
    """Map a GTFS route type, basic or extended, to a transport mode."""
    if route_type in _RAIL_TYPES:
        return Mode.RAIL
    if route_type in _BUS_TYPES:
        return Mode.BUS
    return Mode.OTHER


class _Table:
    """The rows of one GTFS file, read with their line numbers."""

    def __init__(self, archive: zipfile.ZipFile, name: str, required: tuple[str, ...]) -> None:
        self.name = name
        try:
            info = archive.getinfo(name)
        except KeyError as error:
            message = f"{name}: missing from the archive"
            raise GtfsError(message) from error
        if info.file_size > MAX_MEMBER_BYTES:
            message = f"{name}: larger than {MAX_MEMBER_BYTES} bytes once uncompressed"
            raise GtfsError(message)
        with archive.open(info) as raw:
            self._text = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="").read()
        self._reader = csv.DictReader(io.StringIO(self._text))
        header = self._reader.fieldnames or []
        missing = [column for column in required if column not in header]
        if missing:
            message = f"{name}: missing columns {missing}"
            raise GtfsError(message)

    def rows(self) -> Iterator[tuple[int, dict[str, str]]]:
        """Yield ``(line, row)`` with every value stripped of surrounding white space."""
        for row in self._reader:
            yield (
                self._reader.line_num,
                {key: (value or "").strip() for key, value in row.items() if key is not None},
            )

    def error(self, line: int, problem: str) -> GtfsError:
        """An error located at ``line`` of this file."""
        return GtfsError(f"{self.name}, line {line}: {problem}")


def _required(table: _Table, line: int, row: dict[str, str], column: str) -> str:
    value = row.get(column, "")
    if not value:
        raise table.error(line, f"{column} is empty")
    return value


def _optional(row: dict[str, str], column: str) -> str | None:
    return row.get(column) or None


def _integer(table: _Table, line: int, value: str, column: str) -> int:
    try:
        return int(value)
    except ValueError as error:
        raise table.error(line, f"{column} is not an integer: {value!r}") from error


def _date(table: _Table, line: int, value: str, column: str) -> date:
    try:
        return date(int(value[:4]), int(value[4:6]), int(value[6:]))
    except ValueError as error:
        raise table.error(line, f"{column} is not a YYYYMMDD date: {value!r}") from error


def _time(table: _Table, line: int, value: str, column: str) -> int | None:
    if not value:
        return None
    try:
        return ServiceTime.parse(value).seconds
    except DomainError as error:
        raise table.error(line, f"{column}: {error}") from error


def _unique[T](table: _Table, items: Iterator[tuple[int, str, T]]) -> dict[str, T]:
    found: dict[str, T] = {}
    for line, key, item in items:
        if key in found:
            raise table.error(line, f"duplicate id {key!r}")
        found[key] = item
    return found


def _agencies(archive: zipfile.ZipFile) -> dict[str, Agency]:
    table = _Table(archive, "agency.txt", ("agency_name", "agency_timezone"))

    def parse() -> Iterator[tuple[int, str, Agency]]:
        for line, row in table.rows():
            timezone = _required(table, line, row, "agency_timezone")
            try:
                ZoneInfo(timezone)
            except (ZoneInfoNotFoundError, ValueError) as error:
                raise table.error(line, f"unknown time zone {timezone!r}") from error
            agency_id = row.get("agency_id", "") or SINGLE_AGENCY
            yield (
                line,
                agency_id,
                Agency(agency_id, _required(table, line, row, "agency_name"), timezone),
            )

    agencies = _unique(table, parse())
    if not agencies:
        message = "agency.txt: no agency"
        raise GtfsError(message)
    if len({agency.timezone for agency in agencies.values()}) > 1:
        message = "agency.txt: agencies of one feed must share a time zone"
        raise GtfsError(message)
    if SINGLE_AGENCY in agencies and len(agencies) > 1:
        message = "agency.txt: agency_id is required when there are several agencies"
        raise GtfsError(message)
    return agencies


def _stops(archive: zipfile.ZipFile) -> dict[str, Stop]:
    table = _Table(archive, "stops.txt", ("stop_id", "stop_name"))

    def parse() -> Iterator[tuple[int, str, Stop]]:
        for line, row in table.rows():
            stop_id = _required(table, line, row, "stop_id")
            lat, lon = row.get("stop_lat", ""), row.get("stop_lon", "")
            location = None
            if lat or lon:
                try:
                    location = GeoPoint(lat=float(lat), lon=float(lon))
                except (ValueError, DomainError) as error:
                    raise table.error(line, f"invalid position: {error}") from error
            yield line, stop_id, Stop(stop_id, _required(table, line, row, "stop_name"), location)

    return _unique(table, parse())


def _routes(archive: zipfile.ZipFile, agencies: dict[str, Agency]) -> dict[str, Route]:
    table = _Table(archive, "routes.txt", ("route_id", "route_type"))

    def parse() -> Iterator[tuple[int, str, Route]]:
        for line, row in table.rows():
            route_id = _required(table, line, row, "route_id")
            agency_id = row.get("agency_id", "")
            if not agency_id and len(agencies) == 1:
                agency_id = next(iter(agencies))
            if agency_id not in agencies:
                raise table.error(line, f"unknown agency {agency_id!r}")
            route_type = _integer(
                table, line, _required(table, line, row, "route_type"), "route_type"
            )
            yield (
                line,
                route_id,
                Route(
                    route_id,
                    agency_id,
                    _optional(row, "route_short_name"),
                    _optional(row, "route_long_name"),
                    mode_of(route_type),
                ),
            )

    return _unique(table, parse())


def _weekly_patterns(archive: zipfile.ZipFile) -> dict[str, WeeklyPattern]:
    if "calendar.txt" not in archive.namelist():
        return {}
    table = _Table(
        archive,
        "calendar.txt",
        ("service_id", "start_date", "end_date", *(name for name, _ in _WEEKDAY_COLUMNS)),
    )
    patterns: dict[str, WeeklyPattern] = {}
    for line, row in table.rows():
        service_id = _required(table, line, row, "service_id")
        if service_id in patterns:
            raise table.error(line, f"duplicate service {service_id!r}")
        try:
            patterns[service_id] = WeeklyPattern(
                _date(table, line, _required(table, line, row, "start_date"), "start_date"),
                _date(table, line, _required(table, line, row, "end_date"), "end_date"),
                frozenset(day for name, day in _WEEKDAY_COLUMNS if row[name] == "1"),
            )
        except DomainError as error:
            raise table.error(line, str(error)) from error
    return patterns


def _exceptions(
    archive: zipfile.ZipFile,
) -> tuple[defaultdict[str, set[date]], defaultdict[str, set[date]]]:
    added: defaultdict[str, set[date]] = defaultdict(set)
    removed: defaultdict[str, set[date]] = defaultdict(set)
    if "calendar_dates.txt" not in archive.namelist():
        return added, removed
    table = _Table(archive, "calendar_dates.txt", ("service_id", "date", "exception_type"))
    for line, row in table.rows():
        service_id = _required(table, line, row, "service_id")
        day = _date(table, line, _required(table, line, row, "date"), "date")
        match row["exception_type"]:
            case "1":
                added[service_id].add(day)
            case "2":
                removed[service_id].add(day)
            case other:
                raise table.error(line, f"exception_type must be 1 or 2, got {other!r}")
    return added, removed


def _service_dates(archive: zipfile.ZipFile) -> dict[str, frozenset[date]]:
    if not {"calendar.txt", "calendar_dates.txt"} & set(archive.namelist()):
        message = "the archive has neither calendar.txt nor calendar_dates.txt"
        raise GtfsError(message)
    patterns = _weekly_patterns(archive)
    added, removed = _exceptions(archive)
    try:
        return {
            service: active_dates(patterns.get(service), added[service], removed[service])
            for service in patterns.keys() | added.keys() | removed.keys()
        }
    except DomainError as error:
        message = f"calendar_dates.txt: {error}"
        raise GtfsError(message) from error


def _stop_times(
    archive: zipfile.ZipFile, stops: dict[str, Stop]
) -> dict[str, list[tuple[int, StopTime]]]:
    table = _Table(
        archive,
        "stop_times.txt",
        ("trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"),
    )
    by_trip: defaultdict[str, list[tuple[int, StopTime]]] = defaultdict(list)
    for line, row in table.rows():
        stop_id = _required(table, line, row, "stop_id")
        if stop_id not in stops:
            raise table.error(line, f"unknown stop {stop_id!r}")
        trip_id = _required(table, line, row, "trip_id")
        by_trip[trip_id].append(
            (
                line,
                StopTime(
                    trip_id,
                    _integer(
                        table, line, _required(table, line, row, "stop_sequence"), "stop_sequence"
                    ),
                    stop_id,
                    _time(table, line, row["arrival_time"], "arrival_time"),
                    _time(table, line, row["departure_time"], "departure_time"),
                ),
            )
        )
    return by_trip


def _check_trip(
    trip: Trip,
    route: Route,
    agency: Agency,
    stop_times: list[tuple[int, StopTime]],
    stops: dict[str, Stop],
) -> None:
    """Validate the trip with the domain rules, or explain which trip breaks which rule."""
    ordered = sorted(stop_times, key=lambda item: item[1].stop_sequence)
    try:
        ScheduledTrip(
            trip_id=trip.trip_id,
            operator=agency.name,
            numbers=trip.numbers,
            mode=route.mode,
            route=route.short_name,
            headsign=trip.headsign,
            stops=tuple(
                ScheduledStop(
                    sequence=stop_time.stop_sequence,
                    stop_id=stop_time.stop_id,
                    stop_name=stops[stop_time.stop_id].name,
                    location=stops[stop_time.stop_id].location,
                    arrival=None
                    if stop_time.arrival_seconds is None
                    else ServiceTime(stop_time.arrival_seconds),
                    departure=None
                    if stop_time.departure_seconds is None
                    else ServiceTime(stop_time.departure_seconds),
                )
                for _, stop_time in ordered
            ),
        )
    except DomainError as error:
        lines = sorted(line for line, _ in stop_times)
        message = f"stop_times.txt, lines {lines[0]}-{lines[-1]}: {error}"
        raise GtfsError(message) from error


def read_gtfs(path: Path, source_id: str) -> GtfsFeed:
    """Read and validate the GTFS file at ``path``, published by the source ``source_id``.

    Raises:
        GtfsError: if the file is not a valid GTFS archive or breaks a rule.
    """
    try:
        if path.stat().st_size > MAX_ARCHIVE_BYTES:
            message = f"{path.name}: larger than {MAX_ARCHIVE_BYTES} bytes"
            raise GtfsError(message)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        with zipfile.ZipFile(path) as archive:
            return _read(archive, digest, source_id)
    except OSError as error:
        message = f"{path.name}: cannot read the file: {error.strerror}"
        raise GtfsError(message) from error
    except zipfile.BadZipFile as error:
        message = f"{path.name}: not a ZIP archive"
        raise GtfsError(message) from error


@dataclass(frozen=True, slots=True)
class _Context:
    source_id: str
    agencies: dict[str, Agency]
    stops: dict[str, Stop]
    routes: dict[str, Route]
    services: dict[str, frozenset[date]]
    stop_times: dict[str, list[tuple[int, StopTime]]]


def _trips(archive: zipfile.ZipFile, context: _Context) -> tuple[dict[str, Trip], set[str]]:
    """Read the trips; return the imported ones and the ids skipped for lack of a number."""
    table = _Table(archive, "trips.txt", ("route_id", "service_id", "trip_id"))
    trips: dict[str, Trip] = {}
    skipped: set[str] = set()
    for line, row in table.rows():
        trip_id = _required(table, line, row, "trip_id")
        if trip_id in trips or trip_id in skipped:
            raise table.error(line, f"duplicate id {trip_id!r}")
        route = context.routes.get(_required(table, line, row, "route_id"))
        if route is None:
            raise table.error(line, f"unknown route {row['route_id']!r}")
        service_id = _required(table, line, row, "service_id")
        if service_id not in context.services:
            raise table.error(line, f"unknown service {service_id!r}")
        published = row.get("trip_short_name", "")
        try:
            numbers = public_numbers(context.source_id, published)
        except DomainError:
            skipped.add(trip_id)
            continue
        if trip_id not in context.stop_times:
            raise table.error(line, f"trip {trip_id!r} has no stop times")
        trip = Trip(
            trip_id, route.route_id, service_id, numbers, published, _optional(row, "trip_headsign")
        )
        _check_trip(
            trip,
            route,
            context.agencies[route.agency_id],
            context.stop_times[trip_id],
            context.stops,
        )
        trips[trip_id] = trip
    return trips, skipped


def _read(archive: zipfile.ZipFile, digest: str, source_id: str) -> GtfsFeed:
    for name in REQUIRED_FILES:
        if name not in archive.namelist():
            message = f"{name}: missing from the archive"
            raise GtfsError(message)
    agencies = _agencies(archive)
    stops = _stops(archive)
    context = _Context(
        source_id=source_id,
        agencies=agencies,
        stops=stops,
        routes=_routes(archive, agencies),
        services=_service_dates(archive),
        stop_times=_stop_times(archive, stops),
    )
    trips, skipped = _trips(archive, context)
    orphans = context.stop_times.keys() - trips.keys() - skipped
    if orphans:
        message = f"stop_times.txt: stop times of unknown trips, for example {min(orphans)!r}"
        raise GtfsError(message)
    used_services = {trip.service_id for trip in trips.values()}
    dates = {day for service in used_services for day in context.services[service]}
    if not dates:
        message = "the timetable has no service date"
        raise GtfsError(message)
    return GtfsFeed(
        sha256=digest,
        agencies=tuple(agencies.values()),
        stops=tuple(stops.values()),
        routes=tuple(context.routes.values()),
        trips=tuple(trips.values()),
        stop_times=tuple(
            stop_time for trip_id in trips for _, stop_time in context.stop_times[trip_id]
        ),
        service_dates=tuple(
            (service, day)
            for service in sorted(used_services)
            for day in sorted(context.services[service])
        ),
        first_service_date=min(dates),
        last_service_date=max(dates),
        skipped_trips=len(skipped),
    )

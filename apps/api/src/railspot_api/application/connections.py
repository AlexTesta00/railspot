"""Connections at a station: the departures that follow an arrival, with walks and margins.

For each run of a number that calls at the station, the departures from the same stop within the
window are listed with the scheduled window between arrival and departure. While the platforms
and the positions along them are unknown, the walk is bounded over every pair of platforms of the
station (its OpenStreetMap layout), from their nearest points to a conservative upper bound that
adds both platform lengths (:func:`~railspot_api.domain.station_layout.walk_bounds`). Walking
times and margins follow from the assumed walking speeds (:mod:`railspot_api.domain.transfer`).
Answers are on schedule: delays, stairs, escalators, lifts and crowds are not accounted for, and
no connection is guaranteed.

Limits: departures are those of the same service date, from the stop at which the arriving run
calls; a departure after midnight that belongs to the next service date is not found.
"""

from dataclasses import dataclass
from datetime import timedelta
lazy from collections.abc import Callable
lazy from datetime import date, datetime
lazy from zoneinfo import ZoneInfo

from railspot_api.application.errors import InvalidQueryError, NotFoundError
from railspot_api.domain.geo import LocalPlane
from railspot_api.domain.intervals import Interval
from railspot_api.domain.provenance import Known, Provenance, Status, Unknown, Validation
from railspot_api.domain.service_time import ServiceTime, reference_instant
from railspot_api.domain.station_layout import walk_bounds
from railspot_api.domain.stations import search_key
from railspot_api.domain.timetable import run_on
from railspot_api.domain.transfer import ConnectionState, TimeRange, margin, state, walking_time
lazy from railspot_api.application.catalogue import Attribution, SourceRepository, StationRepository
lazy from railspot_api.application.station_layout import StationLayoutRepository
lazy from railspot_api.application.timetable import Timetable, TimetableQueries, TimetableRepository
lazy from railspot_api.domain.provenance import Sourced
lazy from railspot_api.domain.stations import Station
lazy from railspot_api.domain.timetable import Call, TrainRun
lazy from railspot_api.domain.transfer import SpeedRange

ENGINE_SOURCE = "railspot-geometric-engine"
LAYOUT_SOURCE = "openstreetmap"
MAX_WINDOW_MINUTES = 120
STOP_MATCH_M = 1_000.0
"""A timetable stop belongs to a catalogue station when it bears the station's name and lies this
close to the station's position."""


@dataclass(frozen=True, slots=True)
class WalkAssessment:
    """How a connection's walk compares with its scheduled window."""

    distance_m: Interval
    """The shortest and the longest walk between any two platforms of the station."""
    walking_time: TimeRange
    margin: TimeRange
    state: ConnectionState
    platform_pairs: int
    unconnected_pairs: int
    """Pairs of platforms the map connects with no walkway."""


@dataclass(frozen=True, slots=True)
class Connection:
    """A departure that follows the arrival, with its scheduled window and assessment."""

    run: TrainRun
    call: Call
    window_s: float
    assessment: Sourced[WalkAssessment]


@dataclass(frozen=True, slots=True)
class ArrivalConnections:
    """A run arriving at the station, and the departures that follow it."""

    run: TrainRun
    call: Call
    connections: tuple[Connection, ...]


@dataclass(frozen=True, slots=True)
class ConnectionsAnswer:
    """The connections of the runs of a number at a station on a date."""

    number: str
    service_date: date
    station_id: str
    window_minutes: int
    speeds: Known[SpeedRange]
    arrivals: tuple[ArrivalConnections, ...]
    timetables: tuple[Timetable, ...]
    attributions: tuple[Attribution, ...]


def at_station(call: Call, station: Station) -> bool:
    """Whether ``call`` is at ``station``: same name, within :data:`STOP_MATCH_M` of it."""
    if station.search_key is None or not isinstance(station.location, Known):
        return False
    if call.location is None or search_key(call.stop_name) != station.search_key:
        return False
    plane = LocalPlane(station.location.value)
    return plane.distance_m(station.location.value, call.location) <= STOP_MATCH_M


class ConnectionQueries:
    """Finds the connections of a run at a station."""

    def __init__(  # noqa: PLR0913 # The use case reads five repositories and a clock.
        self,
        *,
        runs: TimetableQueries,
        timetables: TimetableRepository,
        stations: StationRepository,
        layouts: StationLayoutRepository,
        sources: SourceRepository,
        speeds: Known[SpeedRange],
        clock: Callable[[], datetime],
    ) -> None:
        """Read through the given use case and repositories."""
        self._runs = runs
        self._timetables = timetables
        self._stations = stations
        self._layouts = layouts
        self._sources = sources
        self._speeds = speeds
        self._clock = clock

    async def connections(
        self, number: str, service_date: date, station_id: str, window_minutes: int
    ) -> ConnectionsAnswer:
        """The departures that follow each arrival of ``number`` at ``station_id``.

        Raises:
            NotFoundError: if the station is not in the catalogue.
            InvalidQueryError: if the window is not within 1 and :data:`MAX_WINDOW_MINUTES`.
            DomainError: if ``number`` is not a valid train number.
        """
        if not 1 <= window_minutes <= MAX_WINDOW_MINUTES:
            message = f"the window must be within 1 and {MAX_WINDOW_MINUTES} minutes"
            raise InvalidQueryError(message)
        station = await self._stations.get(station_id)
        if station is None:
            raise NotFoundError(resource="station", identifier=station_id)
        answer = await self._runs.train_runs(number, service_date)
        policy = await self._sources.display_policy()
        span = await self._span(station_id, policy.allows(LAYOUT_SOURCE))
        timezone = {timetable.source: timetable.timezone for timetable in answer.timetables}
        window = timedelta(minutes=window_minutes)
        cited = {run.provenance.source for run in answer.runs}
        arrivals: list[ArrivalConnections] = []
        for run in answer.runs:
            zone = timezone.get(run.provenance.source)
            for call in run.calls:
                if call.arrival is None or zone is None or not at_station(call, station):
                    continue
                connections = await self._following(
                    run, call, service_date=service_date, zone=zone, window=window, span=span
                )
                cited |= {c.run.provenance.source for c in connections}
                arrivals.append(ArrivalConnections(run, call, connections))
        if isinstance(span, Known) and any(a.connections for a in arrivals):
            cited.add(LAYOUT_SOURCE)
        return ConnectionsAnswer(
            number=answer.number,
            service_date=service_date,
            station_id=station_id,
            window_minutes=window_minutes,
            speeds=self._speeds,
            arrivals=tuple(arrivals),
            timetables=answer.timetables,
            attributions=tuple(await self._sources.attributions(cited)),
        )

    async def _following(  # noqa: PLR0913 # The arrival, its context and the walk to assess.
        self,
        run: TrainRun,
        call: Call,
        *,
        service_date: date,
        zone: ZoneInfo,
        window: timedelta,
        span: Sourced[tuple[Interval, int, int]],
    ) -> tuple[Connection, ...]:
        """The departures from the stop of ``call`` within ``window`` of its arrival."""
        if call.arrival is None:
            return ()
        policy = await self._sources.display_policy()
        origin = reference_instant(service_date, zone)
        earliest = ServiceTime(int((call.arrival - origin).total_seconds()))
        latest = ServiceTime(int((call.arrival + window - origin).total_seconds()))
        connections: list[Connection] = []
        for scheduled in await self._timetables.departures(
            {call.stop_id}, service_date, earliest, latest
        ):
            if not policy.allows(scheduled.timetable.source):
                continue
            other = run_on(
                scheduled.trip,
                service_date,
                scheduled.timetable.timezone,
                scheduled.timetable.provenance(),
            )
            if other.numbers == run.numbers and other.calls == run.calls:
                continue
            for leaving in other.calls:
                if leaving.stop_id != call.stop_id or leaving.departure is None:
                    continue
                window_s = (leaving.departure - call.arrival).total_seconds()
                if 0 <= window_s <= window.total_seconds():
                    connections.append(
                        Connection(other, leaving, window_s, self._assess(window_s, span))
                    )
        return tuple(sorted(connections, key=lambda connection: connection.window_s))

    async def _span(self, station_id: str, displayable: bool) -> Sourced[tuple[Interval, int, int]]:  # noqa: FBT001 # Internal helper.
        """The shortest and longest walk between platforms, the pairs, and the unconnected ones."""
        layout = await self._layouts.layout(station_id)
        if layout is None:
            return Unknown("No OpenStreetMap extract of this station has been imported.")
        if not displayable:
            return Unknown(f"Withheld: RailSpot may not show data of source {LAYOUT_SOURCE!r}.")
        bounds = walk_bounds(layout)
        tracks = len(layout.platform_nodes)
        if not bounds:
            return Unknown("The map shows no platform reachable on foot at this station.")
        span = Interval(
            min(bound.start_m for bound in bounds.values()),
            max(bound.end_m for bound in bounds.values()),
        )
        return Known((span, tracks * tracks, tracks * tracks - len(bounds)), layout.provenance)

    def _assess(
        self, window_s: float, span: Sourced[tuple[Interval, int, int]]
    ) -> Sourced[WalkAssessment]:
        if not isinstance(span, Known):
            return Unknown(f"The walk cannot be assessed. {span.reason}")
        distance, pairs, unconnected = span.value
        walk = walking_time(distance, self._speeds.value)
        left = margin(window_s, walk)
        verdict = state(left)
        if verdict is ConnectionState.FITS and unconnected:
            verdict = ConnectionState.DEPENDS
        return Known(
            WalkAssessment(distance, walk, left, verdict, pairs, unconnected),
            Provenance(
                source=ENGINE_SOURCE,
                retrieved_at=self._clock(),
                status=Status.INFERRED,
                validation=Validation.UNVERIFIED,
                note=(
                    "Computed by RailSpot on schedule from the timetable, the walks between every "
                    "pair of platforms in OpenStreetMap and the assumed walking speeds; delays, "
                    "stairs, escalators and lifts are not included, and nothing is guaranteed."
                ),
            ),
        )

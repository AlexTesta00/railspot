"""Connections at a station: the departures that follow an arrival, with walks and margins.

For each run of a number that calls at the station, the departures from the same stop within the
window are listed with the scheduled window between arrival and departure. While the platforms
and the positions along them are unknown, the walk is bounded over every pair of platforms of the
station (its OpenStreetMap layout), from their nearest points to a conservative upper bound that
adds both platform lengths (:func:`~railspot_api.domain.station_layout.walk_bounds`). Pairs whose
walk the map makes implausible (:mod:`~railspot_api.domain.plausibility`) are left out of the bound
and counted apart, like the pairs the map does not connect. Walking times and margins follow from
the assumed walking speeds (:mod:`railspot_api.domain.transfer`).

Live times
    Where fresh live data give the expected arrival or departure, the window is measured between
    the expected times; elsewhere between the scheduled ones, and each side says which it uses.
    Stale live data are never used. A departure the live data cancel or skip is listed without an
    assessment, and an arrival they cancel or skip has no connection. A departure is listed when
    its scheduled window, or its window on the times used, lies within the requested window, so
    that a connection a delay breaks stays in the answer as too short. Nothing is guaranteed:
    estimates change, and stairs, escalators, lifts and crowds are not accounted for.

Limits: departures are those of the same service date, from the stop at which the arriving run
calls, scheduled after its scheduled arrival; a departure after midnight that belongs to the next
service date is not found, nor one scheduled before the arrival whose delay brings it after.
"""

from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
lazy from collections.abc import Callable
lazy from datetime import date, datetime
lazy from zoneinfo import ZoneInfo

from railspot_api.application.errors import InvalidQueryError, NotFoundError
from railspot_api.application.live import call_view
from railspot_api.domain.geo import LocalPlane
from railspot_api.domain.intervals import Interval
from railspot_api.domain.live import CallLiveState, Freshness
from railspot_api.domain.provenance import Known, Provenance, Status, Unknown, Validation
from railspot_api.domain.service_time import ServiceTime, reference_instant
from railspot_api.domain.station_layout import walk_bounds, walk_checks
from railspot_api.domain.stations import search_key
from railspot_api.domain.timetable import run_on
from railspot_api.domain.transfer import ConnectionState, TimeRange, margin, state, walking_time
lazy from railspot_api.application.catalogue import Attribution, SourceRepository, StationRepository
lazy from railspot_api.application.display import DisplayPolicy
lazy from railspot_api.application.live import LiveCallView, LiveData, LiveRunView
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

_ON_SCHEDULE = (
    "Computed by RailSpot on schedule from the timetable, the plausible walks between the "
    "platforms in OpenStreetMap and the assumed walking speeds; delays, stairs, escalators and "
    "lifts are not included, and nothing is guaranteed."
)
_ON_LIVE_TIMES = (
    "Computed by RailSpot from the expected times of fresh live data and the schedule elsewhere, "
    "the plausible walks between the platforms in OpenStreetMap and the assumed walking speeds; "
    "estimates change, stairs, escalators and lifts are not included, and nothing is guaranteed."
)


class TimeBasis(StrEnum):
    """Which time of an arrival or a departure a window is measured from."""

    SCHEDULED = "scheduled"
    LIVE = "live"
    """The expected time of fresh live data."""


@dataclass(frozen=True, slots=True)
class TimeUsed:
    """The time of an event a window uses; none when live data say the train does not call."""

    instant: datetime | None
    basis: TimeBasis


@dataclass(frozen=True, slots=True)
class WalkAssessment:
    """How a connection's walk compares with its window."""

    distance_m: Interval
    """The shortest and the longest plausible walk between any two platforms of the station."""
    walking_time: TimeRange
    margin: TimeRange
    state: ConnectionState
    platform_pairs: int
    unconnected_pairs: int
    """Pairs of platforms the map connects with no walkway."""
    implausible_pairs: int
    """Pairs of platforms whose walk in the map is implausible, left out of the distance."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Connection:
    """A departure that follows the arrival, with its windows and assessment."""

    run: TrainRun
    call: Call
    scheduled_window_s: float
    live: Sourced[LiveCallView]
    departure: TimeUsed
    window_s: float | None
    """Departure minus arrival on the times used; none when the departure does not take place."""
    assessment: Sourced[WalkAssessment]


@dataclass(frozen=True, slots=True, kw_only=True)
class ArrivalConnections:
    """A run arriving at the station, and the departures that follow it."""

    run: TrainRun
    call: Call
    live: Sourced[LiveCallView]
    arrival: TimeUsed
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

    @property
    def uses_live_times(self) -> bool:
        """Whether any window is measured from a live time."""
        return any(
            arrival.arrival.basis is TimeBasis.LIVE
            or any(c.departure.basis is TimeBasis.LIVE for c in arrival.connections)
            for arrival in self.arrivals
        )


def at_station(call: Call, station: Station) -> bool:
    """Whether ``call`` is at ``station``: same name, within :data:`STOP_MATCH_M` of it."""
    if station.search_key is None or not isinstance(station.location, Known):
        return False
    if call.location is None or search_key(call.stop_name) != station.search_key:
        return False
    plane = LocalPlane(station.location.value)
    return plane.distance_m(station.location.value, call.location) <= STOP_MATCH_M


def time_used(scheduled: datetime, live: Sourced[LiveCallView], *, arrival: bool) -> TimeUsed:
    """The time of an event to measure from: fresh live data where they give it, else the schedule.

    Live data that cancel the run or skip the call leave no time: the event does not take place.
    """
    if not isinstance(live, Known) or live.value.freshness is not Freshness.FRESH:
        return TimeUsed(scheduled, TimeBasis.SCHEDULED)
    view = live.value
    if view.cancelled or view.call is None or view.call.state is CallLiveState.SKIPPED:
        return TimeUsed(None, TimeBasis.LIVE)
    event = view.call.arrival if arrival else view.call.departure
    if event is None:
        return TimeUsed(scheduled, TimeBasis.SCHEDULED)
    return TimeUsed(event.expected, TimeBasis.LIVE)


class ConnectionQueries:
    """Finds the connections of a run at a station."""

    def __init__(  # noqa: PLR0913 # The use case reads five repositories, live data and a clock.
        self,
        *,
        runs: TimetableQueries,
        timetables: TimetableRepository,
        stations: StationRepository,
        layouts: StationLayoutRepository,
        sources: SourceRepository,
        live: LiveData,
        speeds: Known[SpeedRange],
        clock: Callable[[], datetime],
    ) -> None:
        """Read through the given use case and repositories."""
        self._runs = runs
        self._timetables = timetables
        self._stations = stations
        self._layouts = layouts
        self._sources = sources
        self._live = live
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
        context = _Context(
            service_date=service_date,
            window=timedelta(minutes=window_minutes),
            span=span,
            policy=policy,
        )
        arrivals: list[ArrivalConnections] = []
        for run, run_live in zip(answer.runs, answer.live, strict=True):
            zone = timezone.get(run.provenance.source)
            for call in run.calls:
                if call.arrival is None or zone is None or not at_station(call, station):
                    continue
                live = call_view(run_live, call.sequence)
                arrival = time_used(call.arrival, live, arrival=True)
                connections = (
                    ()
                    if arrival.instant is None
                    else await self._following(
                        run,
                        call,
                        _Arrival(call.arrival, arrival.instant, arrival.basis),
                        zone,
                        context,
                    )
                )
                arrivals.append(
                    ArrivalConnections(
                        run=run, call=call, live=live, arrival=arrival, connections=connections
                    )
                )
        return ConnectionsAnswer(
            number=answer.number,
            service_date=service_date,
            station_id=station_id,
            window_minutes=window_minutes,
            speeds=self._speeds,
            arrivals=tuple(arrivals),
            timetables=answer.timetables,
            attributions=tuple(await self._sources.attributions(_cited(arrivals, span))),
        )

    async def _following(  # The arrival, its run and call, and its context.
        self, run: TrainRun, call: Call, arrival: _Arrival, zone: ZoneInfo, context: _Context
    ) -> tuple[Connection, ...]:
        """The departures from the stop of ``call`` within the window after ``arrival``."""
        origin = reference_instant(context.service_date, zone)
        earliest = ServiceTime(int((arrival.scheduled - origin).total_seconds()))
        last = max(arrival.scheduled, arrival.used) + context.window
        latest = ServiceTime(int((last - origin).total_seconds()))
        connections: list[Connection] = []
        for scheduled in await self._timetables.departures(
            {call.stop_id}, context.service_date, earliest, latest
        ):
            if not context.policy.allows(scheduled.timetable.source):
                continue
            other = run_on(
                scheduled.trip,
                context.service_date,
                scheduled.timetable.timezone,
                scheduled.timetable.provenance(),
            )
            if other.numbers == run.numbers and other.calls == run.calls:
                continue
            other_live = self._live.of_run(other, context.policy)
            for leaving in other.calls:
                if leaving.stop_id != call.stop_id:
                    continue
                connection = self._connection(
                    other, leaving, arrival=arrival, run_live=other_live, context=context
                )
                if connection is not None:
                    connections.append(connection)
        return tuple(sorted(connections, key=_order))

    def _connection(
        self,
        run: TrainRun,
        leaving: Call,
        *,
        arrival: _Arrival,
        run_live: Sourced[LiveRunView],
        context: _Context,
    ) -> Connection | None:
        """The connection to ``leaving``, if either of its windows lies within the window."""
        if leaving.departure is None:
            return None
        limit = context.window.total_seconds()
        scheduled_window_s = (leaving.departure - arrival.scheduled).total_seconds()
        live = call_view(run_live, leaving.sequence)
        departure = time_used(leaving.departure, live, arrival=False)
        window_s = (
            None
            if departure.instant is None
            else (departure.instant - arrival.used).total_seconds()
        )
        within = [w for w in (scheduled_window_s, window_s) if w is not None and 0 <= w <= limit]
        if not within:
            return None
        if window_s is None:
            assessment: Sourced[WalkAssessment] = Unknown(_no_departure(live))
        else:
            assessment = self._assess(
                window_s,
                context.span,
                live_times=TimeBasis.LIVE in {arrival.basis, departure.basis},
            )
        return Connection(
            run=run,
            call=leaving,
            scheduled_window_s=scheduled_window_s,
            live=live,
            departure=departure,
            window_s=window_s,
            assessment=assessment,
        )

    async def _span(self, station_id: str, displayable: bool) -> Sourced[_Span]:  # noqa: FBT001 # Internal helper.
        """The plausible walks between the platforms, the pairs, and those left out."""
        layout = await self._layouts.layout(station_id)
        if layout is None:
            return Unknown("No OpenStreetMap extract of this station has been imported.")
        if not displayable:
            return Unknown(f"Withheld: RailSpot may not show data of source {LAYOUT_SOURCE!r}.")
        checks = walk_checks(layout)
        bounds = walk_bounds(layout, checks)
        if not checks:
            return Unknown("The map shows no platform reachable on foot at this station.")
        if not bounds:
            return Unknown(
                "The map gives no plausible walk between platforms of known length at this station."
            )
        pairs = len(layout.platform_nodes) ** 2
        span = _Span(
            distance_m=Interval(
                min(bound.start_m for bound in bounds.values()),
                max(bound.end_m for bound in bounds.values()),
            ),
            pairs=pairs,
            unconnected=pairs - len(checks),
            implausible=sum(not check.plausible for check in checks.values()),
        )
        return Known(span, layout.provenance)

    def _assess(
        self, window_s: float, span: Sourced[_Span], *, live_times: bool
    ) -> Sourced[WalkAssessment]:
        if not isinstance(span, Known):
            return Unknown(f"The walk cannot be assessed. {span.reason}")
        walks = span.value
        walk = walking_time(walks.distance_m, self._speeds.value)
        left = margin(window_s, walk)
        verdict = state(left)
        if verdict is ConnectionState.FITS and (walks.unconnected or walks.implausible):
            verdict = ConnectionState.DEPENDS
        return Known(
            WalkAssessment(
                walks.distance_m,
                walk,
                left,
                verdict,
                walks.pairs,
                walks.unconnected,
                walks.implausible,
            ),
            Provenance(
                source=ENGINE_SOURCE,
                retrieved_at=self._clock(),
                status=Status.INFERRED,
                validation=Validation.UNVERIFIED,
                note=_ON_LIVE_TIMES if live_times else _ON_SCHEDULE,
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class _Span:
    """The walks between the platforms of a station that its connections are assessed with."""

    distance_m: Interval
    """The shortest and the longest plausible walk between any two platforms."""
    pairs: int
    unconnected: int
    """Pairs of platforms the map connects with no walkway."""
    implausible: int
    """Pairs whose walk in the map is implausible, left out of the distance."""


@dataclass(frozen=True, slots=True)
class _Arrival:
    """An arrival that takes place: its scheduled time, and the time its windows use."""

    scheduled: datetime
    used: datetime
    basis: TimeBasis


@dataclass(frozen=True, slots=True, kw_only=True)
class _Context:
    """What every departure of one question is assessed with."""

    service_date: date
    window: timedelta
    span: Sourced[_Span]
    policy: DisplayPolicy


def _order(connection: Connection) -> float:
    """Connections in the order of their window on the times used, else the scheduled one."""
    return connection.scheduled_window_s if connection.window_s is None else connection.window_s


def _no_departure(live: Sourced[LiveCallView]) -> str:
    """Why a departure the live data rule out has no assessment."""
    cancelled = isinstance(live, Known) and live.value.cancelled
    what = "cancel this run" if cancelled else "say that the train will not stop here"
    return f"No connection: the live data {what}."


def _cited(arrivals: list[ArrivalConnections], span: Sourced[object]) -> set[str]:
    """The sources whose data the answer shows."""
    cited: set[str] = set()
    for arrival in arrivals:
        cited.add(arrival.run.provenance.source)
        lives = [arrival.live, *(c.live for c in arrival.connections)]
        cited |= {live.provenance.source for live in lives if isinstance(live, Known)}
        cited |= {c.run.provenance.source for c in arrival.connections}
    if isinstance(span, Known) and any(a.connections for a in arrivals):
        cited.add(LAYOUT_SOURCE)
    return cited

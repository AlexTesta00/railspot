"""Live updates of train runs: expected times, skipped stops, cancellations and freshness.

Model
    A live update of a run states, for some of its calls, the expected arrival and departure, as a
    delay from the schedule or as an instant; that the train will not stop there (*skipped*); or
    that the source has no data from that call on (*no data*). It can also cancel the run. These
    are the trip updates of GTFS-Realtime (reference below); the decoder of a feed maps its own
    forms onto them.

Propagation
    The events of a run are its scheduled arrivals and departures, in order. A delay stated for an
    event applies to every later event until another one is stated; an instant stated for an event
    counts as the delay ``instant - scheduled``. A call marked *no data* stops the propagation: its
    events and the later ones are unknown until the next stated delay. A *skipped* call has no
    event, and the delay propagates over it. Events before the first update are unknown: the source
    says nothing about them, and a run without an update is not "on time".

    The reference speaks of stops; RailSpot applies it event by event, so a delay stated for the
    arrival at a call also sets its departure when the departure is not stated.

Consistency
    An update names calls of its run, by stop sequence or else by stop id, at most once each and in
    the order of the run, and its expected times never go backwards: no departure before its
    arrival, no arrival before the previous departure. An update that breaks a rule is rejected
    whole (provider contract §6).

Freshness
    The age of live data runs from the instant the source measured them. They are *fresh* while
    the age is within the period the source's data stay current, then *stale*: shown with their
    age, never used as live. Beyond the period RailSpot may keep them they are *expired*.

Units
    Delays in whole seconds, positive when late, bounded by :data:`MAX_DELAY_S`; instants in UTC.

Reference
    GTFS-Realtime trip updates (https://gtfs.org/documentation/realtime/feed-entities/trip-updates/)
    and reference (https://gtfs.org/documentation/realtime/reference/), read on 2026-11-30.
"""

from dataclasses import dataclass, field
from datetime import timedelta
from enum import StrEnum
from itertools import pairwise
lazy from datetime import date, datetime

from railspot_api.domain.checks import require_text, require_utc
from railspot_api.domain.errors import DomainError
lazy from railspot_api.domain.timetable import TrainRun

MAX_DELAY_S = 86_400
"""Largest delay accepted, one day either way: larger values reveal unit errors or corrupt data."""

_SECOND = timedelta(seconds=1)
_NO_AGE = timedelta(0)


class StopUpdateKind(StrEnum):
    """What a live update says about a call."""

    TIMES = "times"
    """The expected arrival, departure or both are stated."""
    SKIPPED = "skipped"
    """The train will not stop."""
    NO_DATA = "no-data"
    """The source has no data for this call and the following ones, until the next update."""


@dataclass(frozen=True, slots=True)
class StatedDelay:
    """An event expected ``seconds`` after its scheduled time (before it when negative)."""

    seconds: int

    def __post_init__(self) -> None:
        """Within :data:`MAX_DELAY_S` either way."""
        _require_plausible(self.seconds)


@dataclass(frozen=True, slots=True)
class StatedInstant:
    """An event expected at ``instant``, given to the second."""

    instant: datetime

    def __post_init__(self) -> None:
        """A UTC instant with no fraction of a second."""
        instant = require_utc(self.instant, "expected instant")
        if instant.microsecond:
            message = f"an expected instant is given to the second, got {instant.isoformat()}"
            raise DomainError(message)
        object.__setattr__(self, "instant", instant)


type EventUpdate = StatedDelay | StatedInstant


def delay_of(event: EventUpdate, scheduled: datetime) -> int:
    """The delay, in seconds, that ``event`` states for an event scheduled at ``scheduled``.

    Raises:
        DomainError: if an instant lies more than :data:`MAX_DELAY_S` from the schedule.
    """
    if isinstance(event, StatedDelay):
        return event.seconds
    return _require_plausible((event.instant - scheduled) // _SECOND)


@dataclass(frozen=True, slots=True, kw_only=True)
class StopUpdate:
    """What a live update says about one call, named by its stop sequence or else its stop id."""

    sequence: int | None
    stop_id: str | None
    kind: StopUpdateKind
    arrival: EventUpdate | None = None
    departure: EventUpdate | None = None

    def __post_init__(self) -> None:
        """A call is named; only stated times carry events, and they carry at least one."""
        if self.sequence is None and self.stop_id is None:
            message = "a stop update names its call by stop sequence or by stop id"
            raise DomainError(message)
        if self.sequence is not None and self.sequence < 0:
            message = f"a stop sequence is not negative, got {self.sequence}"
            raise DomainError(message)
        if self.stop_id is not None:
            require_text(self.stop_id, "stop id of a stop update")
        has_events = self.arrival is not None or self.departure is not None
        if self.kind is StopUpdateKind.TIMES and not has_events:
            message = "a stop update with times states an arrival or a departure"
            raise DomainError(message)
        if self.kind is not StopUpdateKind.TIMES and has_events:
            message = f"a stop update of kind {self.kind.value!r} states no times"
            raise DomainError(message)


@dataclass(frozen=True, slots=True, kw_only=True)
class RunUpdate:
    """A live update of the run of a timetable trip on a service date."""

    trip_id: str
    service_date: date
    measured_at: datetime
    """When the source measured the run's progress or, if it does not say, created its feed."""
    cancelled: bool = False
    stops: tuple[StopUpdate, ...] = ()

    def __post_init__(self) -> None:
        """A trip id, a UTC measurement instant, and no stop update for a cancelled run."""
        require_text(self.trip_id, "trip id of a run update")
        object.__setattr__(self, "measured_at", require_utc(self.measured_at, "measured_at"))
        if self.cancelled and self.stops:
            message = f"the cancelled run of trip {self.trip_id!r} has no stop update"
            raise DomainError(message)


class CallLiveState(StrEnum):
    """What the live data say about a call of a run."""

    EXPECTED = "expected"
    """Expected times are known, stated for the call or propagated from an earlier one."""
    SKIPPED = "skipped"
    """The train will not stop."""
    NO_DATA = "no-data"
    """The live data give no time for this call."""


@dataclass(frozen=True, slots=True)
class LiveEvent:
    """An expected arrival or departure."""

    expected: datetime
    delay_s: int
    stated: bool
    """Stated by the source for this event, rather than propagated from an earlier one."""


@dataclass(frozen=True, slots=True, kw_only=True)
class LiveCall:
    """The live state of one call, identified by its stop sequence."""

    sequence: int
    state: CallLiveState
    arrival: LiveEvent | None = None
    departure: LiveEvent | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class LiveRun:
    """What a live update says about a run: cancelled, or the live state of each of its calls."""

    cancelled: bool
    calls: tuple[LiveCall, ...]

    def at(self, sequence: int) -> LiveCall | None:
        """The live state of the call with stop sequence ``sequence``, if the run has one."""
        return next((call for call in self.calls if call.sequence == sequence), None)


_CALL_STATES = {
    StopUpdateKind.SKIPPED: CallLiveState.SKIPPED,
    StopUpdateKind.NO_DATA: CallLiveState.NO_DATA,
}


def apply_update(run: TrainRun, update: RunUpdate) -> LiveRun:
    """The live state of every call of ``run`` under ``update`` (see the module documentation).

    Raises:
        DomainError: if the update belongs to another run, names its calls wrongly or out of
            order, or makes the expected times go backwards.
    """
    if (update.trip_id, update.service_date) != (run.trip_id, run.service_date):
        message = (
            f"the update of trip {update.trip_id!r} on {update.service_date} does not belong to "
            f"trip {run.trip_id!r} on {run.service_date}"
        )
        raise DomainError(message)
    if update.cancelled:
        return LiveRun(cancelled=True, calls=())
    stated = _match(run, update.stops)
    delay: int | None = None
    calls: list[LiveCall] = []
    for call in run.calls:
        stop = stated.get(call.sequence)
        if stop is not None and stop.kind is not StopUpdateKind.TIMES:
            if stop.kind is StopUpdateKind.NO_DATA:
                delay = None
            calls.append(LiveCall(sequence=call.sequence, state=_CALL_STATES[stop.kind]))
            continue
        arrival, delay = _event(call.arrival, None if stop is None else stop.arrival, delay)
        departure, delay = _event(call.departure, None if stop is None else stop.departure, delay)
        known = arrival is not None or departure is not None
        calls.append(
            LiveCall(
                sequence=call.sequence,
                state=CallLiveState.EXPECTED if known else CallLiveState.NO_DATA,
                arrival=arrival,
                departure=departure,
            )
        )
    _require_forward(calls)
    return LiveRun(cancelled=False, calls=tuple(calls))


def _match(run: TrainRun, stops: tuple[StopUpdate, ...]) -> dict[int, StopUpdate]:
    """The stop updates by the sequence of the call they name, checked against the run."""
    positions = {call.sequence: index for index, call in enumerate(run.calls)}
    matched: dict[int, StopUpdate] = {}
    previous = -1
    for stop in stops:
        index = _position(run, positions, stop)
        if index <= previous:
            message = f"the stop updates of trip {run.trip_id!r} do not follow the order of the run"
            raise DomainError(message)
        previous = index
        matched[run.calls[index].sequence] = stop
    return matched


def _position(run: TrainRun, positions: dict[int, int], stop: StopUpdate) -> int:
    """The index in ``run`` of the call ``stop`` names."""
    if stop.sequence is not None:
        index = positions.get(stop.sequence)
        if index is None:
            message = f"trip {run.trip_id!r} has no call with stop sequence {stop.sequence}"
            raise DomainError(message)
        if stop.stop_id is not None and run.calls[index].stop_id != stop.stop_id:
            message = (
                f"call {stop.sequence} of trip {run.trip_id!r} is at stop "
                f"{run.calls[index].stop_id!r}, not {stop.stop_id!r}"
            )
            raise DomainError(message)
        return index
    indices = [index for index, call in enumerate(run.calls) if call.stop_id == stop.stop_id]
    if len(indices) != 1:
        message = (
            f"stop {stop.stop_id!r} names {len(indices)} calls of trip {run.trip_id!r}; "
            "an update by stop id needs exactly one"
        )
        raise DomainError(message)
    return indices[0]


def _event(
    scheduled: datetime | None, stated: EventUpdate | None, delay: int | None
) -> tuple[LiveEvent | None, int | None]:
    """The expected event at ``scheduled``, and the delay that propagates past it."""
    if scheduled is None:
        return None, delay
    if stated is not None:
        delay = delay_of(stated, scheduled)
        return LiveEvent(scheduled + delay * _SECOND, delay, stated=True), delay
    if delay is None:
        return None, None
    return LiveEvent(scheduled + delay * _SECOND, delay, stated=False), delay


def _require_forward(calls: list[LiveCall]) -> None:
    """Expected times never go backwards along the run."""
    events = [
        (call.sequence, event.expected)
        for call in calls
        for event in (call.arrival, call.departure)
        if event is not None
    ]
    for (_, earlier), (sequence, later) in pairwise(events):
        if later < earlier:
            message = f"the expected times go backwards at call {sequence}"
            raise DomainError(message)


def _require_plausible(delay_s: int) -> int:
    if abs(delay_s) > MAX_DELAY_S:
        message = f"a delay of {delay_s} s exceeds {MAX_DELAY_S} s either way"
        raise DomainError(message)
    return delay_s


class Freshness(StrEnum):
    """How current live data are, from their age."""

    FRESH = "fresh"
    """Within the period the source's data stay current: usable as live."""
    STALE = "stale"
    """Past that period: shown with their age, never used as live."""
    EXPIRED = "expired"
    """Older than RailSpot may keep them: discarded."""


@dataclass(frozen=True, slots=True, kw_only=True)
class FreshnessPolicy:
    """How long a source's live data stay current, and how long RailSpot may keep them."""

    current_for: timedelta
    kept_for: timedelta

    def __post_init__(self) -> None:
        """A positive current period, within the keeping period."""
        if not _NO_AGE < self.current_for <= self.kept_for:
            message = (
                "live data stay current for a positive period, no longer than they are kept; "
                f"got {self.current_for} and {self.kept_for}"
            )
            raise DomainError(message)

    def freshness(self, measured_at: datetime, now: datetime) -> Freshness:
        """The freshness at ``now`` of data measured at ``measured_at``."""
        age = age_of(measured_at, now)
        if age <= self.current_for:
            return Freshness.FRESH
        if age <= self.kept_for:
            return Freshness.STALE
        return Freshness.EXPIRED


def age_of(measured_at: datetime, now: datetime) -> timedelta:
    """The age at ``now`` of data measured at ``measured_at``; a clock ahead of ``now`` gives 0."""
    return max(require_utc(now, "now") - require_utc(measured_at, "measured_at"), _NO_AGE)


@dataclass(frozen=True, slots=True, kw_only=True)
class LiveFeed:
    """The run updates of one feed, as its source created them."""

    created_at: datetime
    updates: tuple[RunUpdate, ...]
    unused: int = 0
    """Updates RailSpot does not apply: trips a timetable cannot hold (added, duplicated, new or
    unscheduled ones) and updates that do not name a trip and a service date."""
    rejected: int = 0
    """Updates refused for implausible values; the rest of the feed is still used."""
    _index: dict[tuple[str, date], RunUpdate] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        """A UTC creation instant, counts that are not negative, one update per run at most."""
        object.__setattr__(self, "created_at", require_utc(self.created_at, "created_at"))
        if self.unused < 0 or self.rejected < 0:
            message = f"update counts are not negative, got {self.unused} and {self.rejected}"
            raise DomainError(message)
        index: dict[tuple[str, date], RunUpdate] = {}
        for update in self.updates:
            key = (update.trip_id, update.service_date)
            if key in index:
                message = f"the feed updates trip {key[0]!r} on {key[1]} twice"
                raise DomainError(message)
            index[key] = update
        object.__setattr__(self, "_index", index)

    def update_of(self, trip_id: str, service_date: date) -> RunUpdate | None:
        """The update of the run of ``trip_id`` on ``service_date``, if the feed has one."""
        return self._index.get((trip_id, service_date))

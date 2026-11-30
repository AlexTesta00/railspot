"""Scheduled trips and the train runs they produce on a service date.

A *trip* is the published schedule of a train number, with times relative to its service day
(:mod:`railspot_api.domain.service_time`). A *train run* is that trip on one service date, with
absolute UTC instants. A train number alone never identifies a run: the operator, the number and
the service date do (provider contract §4).
"""

import re
from dataclasses import dataclass
from enum import StrEnum
lazy from datetime import date, datetime
lazy from zoneinfo import ZoneInfo

from railspot_api.domain.checks import require_slug, require_text
from railspot_api.domain.errors import DomainError
from railspot_api.domain.provenance import Provenance, Sourced, Status, Unknown
from railspot_api.domain.service_time import ServiceTime, scheduled_instant
lazy from railspot_api.domain.geo import GeoPoint

_TRAIN_NUMBER = re.compile(r"[0-9A-Z]{1,10}")
PLATFORM_NOT_COVERED = Unknown(
    "Platform assignment is not covered: no authorized source publishes it "
    "(see the coverage register)."
)
"""Platform of every call until an authorized source exists (Sprint 1 data gate, ADR-0010)."""


class Mode(StrEnum):
    """Transport mode of a trip, from the timetable's route type."""

    RAIL = "rail"
    BUS = "bus"
    OTHER = "other"


def normalise_train_number(raw: str) -> str:
    """Return the canonical form of a public train number.

    White space is trimmed, letters are upper-cased, and leading zeros of an all-digit number are
    dropped, so that ``"04042"`` (as one timetable publishes it) and ``"4042"`` match.

    Raises:
        DomainError: if the number is empty or contains other characters than letters and digits.
    """
    number = raw.strip().upper()
    if number.isdigit():
        number = number.lstrip("0") or "0"
    if not _TRAIN_NUMBER.fullmatch(number):
        message = f"invalid train number {raw!r}"
        raise DomainError(message)
    return number


@dataclass(frozen=True, slots=True, kw_only=True)
class ScheduledStop:
    """One stop of a trip as published: times relative to the service day."""

    sequence: int
    stop_id: str
    stop_name: str
    location: GeoPoint | None
    arrival: ServiceTime | None
    departure: ServiceTime | None

    def __post_init__(self) -> None:
        """A stop has a non-negative sequence, a name and departs no earlier than it arrives."""
        if self.sequence < 0:
            message = f"stop sequence must not be negative, got {self.sequence}"
            raise DomainError(message)
        require_text(self.stop_id, "stop id")
        require_text(self.stop_name, f"name of stop {self.stop_id!r}")
        if (
            self.arrival is not None
            and self.departure is not None
            and self.departure < self.arrival
        ):
            message = f"stop {self.stop_id!r} departs before it arrives"
            raise DomainError(message)


@dataclass(frozen=True, slots=True, kw_only=True)
class ScheduledTrip:
    """A published trip: its public numbers and its ordered stops.

    A train that changes number on the way has several public numbers, all of which identify it.
    """

    trip_id: str
    operator: str
    numbers: tuple[str, ...]
    mode: Mode
    route: str | None
    headsign: str | None
    stops: tuple[ScheduledStop, ...]

    def __post_init__(self) -> None:
        """Validate the stop order and the time order along the trip."""
        require_text(self.trip_id, "trip id")
        require_text(self.operator, f"operator of trip {self.trip_id!r}")
        numbers = tuple(dict.fromkeys(normalise_train_number(number) for number in self.numbers))
        if not numbers:
            message = f"trip {self.trip_id!r} has no public number"
            raise DomainError(message)
        object.__setattr__(self, "numbers", numbers)
        if len(self.stops) < 2:  # noqa: PLR2004 # A trip joins at least two stops.
            message = f"trip {self.trip_id!r} has fewer than two stops"
            raise DomainError(message)
        sequences = [stop.sequence for stop in self.stops]
        if sequences != sorted(set(sequences)):
            message = f"stop sequences of trip {self.trip_id!r} are not strictly increasing"
            raise DomainError(message)
        if self.stops[0].departure is None or self.stops[-1].arrival is None:
            message = f"trip {self.trip_id!r} needs a first departure and a last arrival"
            raise DomainError(message)
        times = [
            moment
            for stop in self.stops
            for moment in (stop.arrival, stop.departure)
            if moment is not None
        ]
        if times != sorted(times):
            message = f"times of trip {self.trip_id!r} go backwards"
            raise DomainError(message)


@dataclass(frozen=True, slots=True, kw_only=True)
class Call:
    """A train run at one stop, with UTC instants."""

    sequence: int
    stop_id: str
    stop_name: str
    location: GeoPoint | None
    arrival: datetime | None
    departure: datetime | None
    platform: Sourced[str]


@dataclass(frozen=True, slots=True, kw_only=True)
class TrainRun:
    """A trip on one service date: what a passenger rides.

    ``trip_id`` is the trip's identifier in its timetable, which live updates of the same source
    family refer to; it is not a public identifier.
    """

    trip_id: str
    operator: str
    numbers: tuple[str, ...]
    service_date: date
    mode: Mode
    route: str | None
    headsign: str | None
    calls: tuple[Call, ...]
    provenance: Provenance

    def __post_init__(self) -> None:
        """A run comes from a timetable, so its status is ``scheduled``."""
        if self.provenance.status is not Status.SCHEDULED:
            message = "a train run built from a timetable must have status 'scheduled'"
            raise DomainError(message)


def run_on(
    trip: ScheduledTrip, service_date: date, zone: ZoneInfo, provenance: Provenance
) -> TrainRun:
    """Return ``trip`` as a train run on ``service_date``, with instants computed in ``zone``.

    Whether the trip actually runs on that date is decided by its service calendar, not here.
    """
    require_slug(provenance.source, "provenance source")

    def instant(moment: ServiceTime | None) -> datetime | None:
        return None if moment is None else scheduled_instant(service_date, moment, zone)

    calls = tuple(
        Call(
            sequence=stop.sequence,
            stop_id=stop.stop_id,
            stop_name=stop.stop_name,
            location=stop.location,
            arrival=instant(stop.arrival),
            departure=instant(stop.departure),
            platform=PLATFORM_NOT_COVERED,
        )
        for stop in trip.stops
    )
    return TrainRun(
        trip_id=trip.trip_id,
        operator=trip.operator,
        numbers=trip.numbers,
        service_date=service_date,
        mode=trip.mode,
        route=trip.route,
        headsign=trip.headsign,
        calls=calls,
        provenance=provenance,
    )

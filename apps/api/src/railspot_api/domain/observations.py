"""Passenger observations: what a person at a station reports seeing, kept anonymous.

Kinds (D-0060)
    *platform*: the track a run used at a station, as the platform signs name it. *coach-position*:
    the sector of the platform, as its signs letter it, at which a part of the run stopped: its
    front, or a coach by the number it shows. Regional trains seldom number their coaches, so the
    front is what most passengers can report; it is also the stopping position the geometric engine
    needs (ADR-0014).

What a report holds (D-0058)
    The station, the run it is about (the trip of a timetable on a service date, with the public
    number), what was seen, the minute it arrived, when it expires and the version of the notice the
    passenger confirmed. Nothing about the person: no account, device, address or position.

Retention (D-0059)
    Twelve calendar months from the minute a report arrived. A month without that day ends the
    period on its last day: a report of 29 February is kept until 28 February of the next year.

Status
    Reports are values a person stated and nobody verified (``reported``): they are used in no
    answer until a later sprint defines and validates how.
"""

import calendar
import re
from dataclasses import dataclass
from enum import StrEnum
lazy from datetime import date, datetime
lazy from uuid import UUID

from railspot_api.domain.checks import require_slug, require_text, require_utc
from railspot_api.domain.errors import DomainError
from railspot_api.domain.timetable import normalise_train_number

RETENTION_MONTHS = 12
MAX_COACH_NUMBER = 99
"""Coach numbers on Italian trains stay below it; larger values are mistakes."""

_TRACK = re.compile(r"[0-9A-Za-z](?:[0-9A-Za-z -]{0,14}[0-9A-Za-z])?")
_SECTOR = re.compile(r"[A-Z]")
_MONTHS_PER_YEAR = 12


class ObservationKind(StrEnum):
    """What a passenger reports."""

    PLATFORM = "platform"
    COACH_POSITION = "coach-position"


def normalise_track(raw: str) -> str:
    """A track as the platform signs name it, with single spaces (for example ``1 Est``).

    Raises:
        DomainError: if it is not 1 to 16 letters, digits, spaces or hyphens, starting and ending
            with a letter or a digit.
    """
    track = " ".join(raw.split())
    if not _TRACK.fullmatch(track):
        message = f"invalid track {raw!r}"
        raise DomainError(message)
    return track


@dataclass(frozen=True, slots=True)
class FrontOfTrain:
    """The front of the train in its direction of travel."""


@dataclass(frozen=True, slots=True)
class NumberedCoach:
    """A coach by the number it shows to passengers."""

    number: int

    def __post_init__(self) -> None:
        """A coach number between 1 and :data:`MAX_COACH_NUMBER`."""
        if not 1 <= self.number <= MAX_COACH_NUMBER:
            message = f"a coach number is within 1 and {MAX_COACH_NUMBER}, got {self.number}"
            raise DomainError(message)


type TrainPart = FrontOfTrain | NumberedCoach


@dataclass(frozen=True, slots=True)
class CoachPosition:
    """The sector of the platform, as its signs letter it, at which a part of the train stopped."""

    part: TrainPart
    sector: str

    def __post_init__(self) -> None:
        """A single letter, upper-cased."""
        sector = self.sector.strip().upper()
        if not _SECTOR.fullmatch(sector):
            message = f"a sector is a single letter, got {self.sector!r}"
            raise DomainError(message)
        object.__setattr__(self, "sector", sector)


@dataclass(frozen=True, slots=True, kw_only=True)
class ObservedRun:
    """The run a report is about: a trip of a timetable on a service date, and its number."""

    timetable: str
    trip_id: str
    service_date: date
    number: str

    def __post_init__(self) -> None:
        """A timetable id, a trip id and a canonical public number."""
        require_slug(self.timetable, "timetable of an observed run")
        require_text(self.trip_id, "trip id of an observed run")
        object.__setattr__(self, "number", normalise_train_number(self.number))


@dataclass(frozen=True, slots=True, kw_only=True)
class Observation:
    """One anonymous report of a passenger (module documentation)."""

    id: UUID
    station_id: str
    run: ObservedRun
    track: str
    position: CoachPosition | None
    """Where a part of the train stopped; none for a report of the platform only."""
    received_at: datetime
    notice: str
    """The version of the notice the passenger confirmed."""

    def __post_init__(self) -> None:
        """A catalogue station, a valid track, a notice version, and the minute of arrival."""
        require_slug(self.station_id, "station of an observation")
        object.__setattr__(self, "track", normalise_track(self.track))
        require_text(self.notice, "notice version of an observation")
        object.__setattr__(self, "received_at", minute_of(self.received_at))

    @property
    def kind(self) -> ObservationKind:
        """What the report is about."""
        return ObservationKind.PLATFORM if self.position is None else ObservationKind.COACH_POSITION

    @property
    def kept_until(self) -> datetime:
        """When the report expires and is deleted: :data:`RETENTION_MONTHS` after its arrival."""
        return months_after(self.received_at, RETENTION_MONTHS)


def minute_of(instant: datetime) -> datetime:
    """``instant`` in UTC, without seconds: reports keep no finer time than their minute.

    Raises:
        DomainError: if ``instant`` is naive.
    """
    return require_utc(instant, "instant").replace(second=0, microsecond=0)


def months_after(instant: datetime, months: int) -> datetime:
    """``instant`` moved ``months`` calendar months later; a missing day becomes the month's last.

    Raises:
        DomainError: if ``months`` is negative or ``instant`` is naive.
    """
    if months < 0:
        message = f"months must not be negative, got {months}"
        raise DomainError(message)
    moment = require_utc(instant, "instant")
    year, month = divmod(moment.month - 1 + months, _MONTHS_PER_YEAR)
    target_year, target_month = moment.year + year, month + 1
    day = min(moment.day, calendar.monthrange(target_year, target_month)[1])
    return moment.replace(year=target_year, month=target_month, day=day)

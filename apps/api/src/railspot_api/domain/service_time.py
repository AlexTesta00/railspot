"""Scheduled times as durations within a service day, following the GTFS definition.

Model
    A scheduled time is the number of seconds elapsed since the *reference instant* of its
    service day: noon minus 12 hours, in the timetable's time zone (GTFS reference,
    ``stop_times.txt``). The scheduled instant is therefore

        instant = (local noon of the service date, as UTC) - 12 h + seconds

Units and conventions
    Seconds (SI); instants are UTC. Times may exceed 24:00:00 for services that run past
    midnight of their service date.

Why noon
    On days without a daylight-saving change the reference instant is local midnight. On change
    days it is one hour away from midnight, and durations stay linear: ``12:00:00`` is always local
    noon, and two scheduled times always differ by exactly their difference in seconds.

Limits
    Zones whose local noon is skipped or repeated are rejected (none in Europe). Durations are
    bounded by :data:`MAX_SERVICE_SECONDS` to catch corrupt data.

Reference
    GTFS Schedule reference, field ``arrival_time`` of ``stop_times.txt``
    (https://gtfs.org/documentation/schedule/reference/#stop_timestxt).
"""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Self
lazy from zoneinfo import ZoneInfo

from railspot_api.domain.errors import DomainError

SECONDS_PER_HOUR = 3_600
SECONDS_PER_DAY = 86_400
MAX_SERVICE_SECONDS = 7 * SECONDS_PER_DAY - 1
"""Upper bound of a scheduled time, 167:59:59: a week-long run is already implausible."""

_SERVICE_TIME = re.compile(r"(?P<hours>[0-9]{1,3}):(?P<minutes>[0-5][0-9]):(?P<seconds>[0-5][0-9])")
_NOON = time(12)
_HALF_DAY = timedelta(hours=12)


@dataclass(frozen=True, slots=True, order=True)
class ServiceTime:
    """Seconds elapsed since the reference instant of a service day."""

    seconds: int

    def __post_init__(self) -> None:
        """Reject negative and implausibly large durations."""
        if not 0 <= self.seconds <= MAX_SERVICE_SECONDS:
            message = (
                f"service time must be within 0 and {MAX_SERVICE_SECONDS} s, got {self.seconds}"
            )
            raise DomainError(message)

    @classmethod
    def parse(cls, text: str) -> Self:
        """Parse GTFS ``H:MM:SS`` or ``HH:MM:SS``; hours may exceed 23."""
        match = _SERVICE_TIME.fullmatch(text)
        if match is None:
            message = f"invalid service time {text!r}: expected H:MM:SS"
            raise DomainError(message)
        hours, minutes, seconds = (int(match[name]) for name in ("hours", "minutes", "seconds"))
        return cls(hours * SECONDS_PER_HOUR + minutes * 60 + seconds)

    def __str__(self) -> str:
        """Format as ``HH:MM:SS`` (at least two digits for the hours)."""
        hours, remainder = divmod(self.seconds, SECONDS_PER_HOUR)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def reference_instant(service_date: date, zone: ZoneInfo) -> datetime:
    """Return noon minus 12 hours of ``service_date`` in ``zone``, as a UTC instant.

    Raises:
        DomainError: if local noon of that date does not exist or is ambiguous in ``zone``.
    """
    noon = datetime.combine(service_date, _NOON, tzinfo=zone)
    earlier, later = noon.astimezone(UTC), noon.replace(fold=1).astimezone(UTC)
    if earlier.astimezone(zone).replace(tzinfo=None) != noon.replace(tzinfo=None):
        message = f"local noon of {service_date} does not exist in {zone.key}"
        raise DomainError(message)
    if earlier != later:
        message = f"local noon of {service_date} is ambiguous in {zone.key}"
        raise DomainError(message)
    return earlier - _HALF_DAY


def scheduled_instant(service_date: date, service_time: ServiceTime, zone: ZoneInfo) -> datetime:
    """Return the UTC instant of ``service_time`` on ``service_date`` in ``zone``."""
    return reference_instant(service_date, zone) + timedelta(seconds=service_time.seconds)

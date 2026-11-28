"""Service calendars: on which dates a scheduled service runs (GTFS ``calendar`` model).

A service runs on the dates of its weekly pattern, plus the dates explicitly added, minus the
dates explicitly removed. Dates are service dates in the timetable's time zone.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from enum import IntEnum
lazy from collections.abc import Iterable

from railspot_api.domain.errors import DomainError

_ONE_DAY = timedelta(days=1)


class Weekday(IntEnum):
    """Days of the week, numbered like :meth:`datetime.date.weekday`."""

    MONDAY = 0
    TUESDAY = 1
    WEDNESDAY = 2
    THURSDAY = 3
    FRIDAY = 4
    SATURDAY = 5
    SUNDAY = 6


@dataclass(frozen=True, slots=True)
class WeeklyPattern:
    """A service running on some weekdays between two dates, both included."""

    start: date
    end: date
    weekdays: frozenset[Weekday]

    def __post_init__(self) -> None:
        """The period must not be inverted."""
        if self.start > self.end:
            message = f"weekly pattern starts on {self.start}, after its end {self.end}"
            raise DomainError(message)

    def dates(self) -> frozenset[date]:
        """Every date of the period whose weekday belongs to the pattern."""
        days = (self.end - self.start).days + 1
        candidates = (self.start + _ONE_DAY * offset for offset in range(days))
        return frozenset(day for day in candidates if day.weekday() in self.weekdays)


def active_dates(
    pattern: WeeklyPattern | None, added: Iterable[date], removed: Iterable[date]
) -> frozenset[date]:
    """Return the dates a service runs on.

    Raises:
        DomainError: if a date is both added and removed, which GTFS forbids.
    """
    added_dates, removed_dates = frozenset(added), frozenset(removed)
    contradictory = added_dates & removed_dates
    if contradictory:
        message = f"dates both added and removed: {sorted(contradictory)}"
        raise DomainError(message)
    base = pattern.dates() if pattern is not None else frozenset()
    return (base | added_dates) - removed_dates

"""Closed intervals of positions along an axis, in metres.

An :class:`Interval` ``[start_m, end_m]``, with ``start_m <= end_m``, is the set of positions
between its bounds, both included; when the bounds are equal it is a single position. Intervals
describe where something is, or may be, along a train or a platform (ADR-0014).
"""

import math
from dataclasses import dataclass
lazy from collections.abc import Iterable

from railspot_api.domain.errors import DomainError


@dataclass(frozen=True, slots=True)
class Interval:
    """The closed interval ``[start_m, end_m]``."""

    start_m: float
    end_m: float

    def __post_init__(self) -> None:
        """Bounds are finite and ordered."""
        if not (math.isfinite(self.start_m) and math.isfinite(self.end_m)):
            message = f"interval bounds must be finite, got [{self.start_m!r}, {self.end_m!r}]"
            raise DomainError(message)
        if self.start_m > self.end_m:
            message = f"interval start {self.start_m} exceeds its end {self.end_m}"
            raise DomainError(message)

    @classmethod
    def point(cls, position_m: float) -> Interval:
        """The interval that holds one position."""
        return cls(position_m, position_m)

    @property
    def width_m(self) -> float:
        """``end_m - start_m``."""
        return self.end_m - self.start_m

    def shifted(self, offset_m: float) -> Interval:
        """Every position moved by ``offset_m``."""
        return Interval(self.start_m + offset_m, self.end_m + offset_m)

    def contains(self, other: Interval) -> bool:
        """Whether every position of ``other`` belongs to this interval."""
        return self.start_m <= other.start_m and other.end_m <= self.end_m

    def overlaps(self, other: Interval) -> bool:
        """Whether the two intervals share a stretch of positive length."""
        return max(self.start_m, other.start_m) < min(self.end_m, other.end_m)

    def intersection(self, other: Interval) -> Interval | None:
        """The positions both intervals hold, or ``None`` when they hold none in common."""
        start, end = max(self.start_m, other.start_m), min(self.end_m, other.end_m)
        return Interval(start, end) if start <= end else None


def hull(intervals: Iterable[Interval]) -> Interval:
    """The smallest interval that contains all of ``intervals``.

    Raises:
        DomainError: if ``intervals`` is empty.
    """
    items = tuple(intervals)
    if not items:
        message = "the hull of no interval is undefined"
        raise DomainError(message)
    return Interval(min(i.start_m for i in items), max(i.end_m for i in items))


def union(intervals: Iterable[Interval]) -> tuple[Interval, ...]:
    """The positions held by any of ``intervals``, as ordered, disjoint intervals.

    Intervals that overlap or touch are merged, so no two results share a position.
    """
    merged: list[Interval] = []
    for interval in sorted(intervals, key=lambda i: (i.start_m, i.end_m)):
        if merged and interval.start_m <= merged[-1].end_m:
            last = merged[-1]
            merged[-1] = Interval(last.start_m, max(last.end_m, interval.end_m))
        else:
            merged.append(interval)
    return tuple(merged)

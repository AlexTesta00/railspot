"""Connections between two runs at a station: walking times and margins as intervals.

Quantities
    ``w``: the scheduled window, in seconds, from the scheduled arrival of the first run to the
    scheduled departure of the second. ``D = [d1, d2]``: the walking distance between their
    platforms, in metres; while the platforms and the positions along them are unknown, it spans
    every pair of platforms of the station, from their nearest points to an upper bound that adds
    both platform lengths. ``V = [v1, v2]``: the walking speeds assumed, in metres per second.

Formulas
    The walking time is ``T = [d1 / v2, d2 / v1]``: the shortest walk at the fastest speed, and
    the longest at the slowest. The margin is ``M = w - T = [w - d2 / v1, w - d1 / v2]``.

States
    ``fits`` when ``M`` lies at or above zero: on schedule, the walk fits whatever the platforms
    and the speed within the range. ``depends`` when ``M`` straddles zero: it fits for some
    platforms or speeds and not for others. ``too-short`` when ``M`` lies below zero: even the
    shortest walk at the fastest speed does not fit. No state is a guarantee.

Limits
    Delays, time on stairs, escalators and lifts, waiting for lifts, luggage and crowds are not
    accounted for; the speeds are an assumption, not a measurement of the passenger.
"""

import math
from dataclasses import dataclass
from enum import StrEnum

from railspot_api.domain.errors import DomainError
lazy from railspot_api.domain.intervals import Interval

MAX_WALKING_SPEED_M_S = 3.0
"""Faster than walking: larger values reveal unit errors."""


class ConnectionState(StrEnum):
    """Whether a connection fits on schedule, given the range of walking times."""

    FITS = "fits"
    DEPENDS = "depends"
    TOO_SHORT = "too-short"


@dataclass(frozen=True, slots=True)
class TimeRange:
    """A closed range of durations ``[lower_s, upper_s]``, in seconds; either may be negative."""

    lower_s: float
    upper_s: float

    def __post_init__(self) -> None:
        """Finite and ordered bounds."""
        if not (math.isfinite(self.lower_s) and math.isfinite(self.upper_s)):
            message = "a time range needs finite bounds"
            raise DomainError(message)
        if self.lower_s > self.upper_s:
            message = (
                f"time range lower bound {self.lower_s} exceeds its upper bound {self.upper_s}"
            )
            raise DomainError(message)


@dataclass(frozen=True, slots=True)
class SpeedRange:
    """The range of walking speeds assumed, in metres per second."""

    slow_m_s: float
    fast_m_s: float

    def __post_init__(self) -> None:
        """Positive, finite and ordered speeds, no faster than walking."""
        if not all(math.isfinite(v) for v in (self.slow_m_s, self.fast_m_s)):
            message = "walking speeds must be finite"
            raise DomainError(message)
        if not 0 < self.slow_m_s <= self.fast_m_s <= MAX_WALKING_SPEED_M_S:
            message = (
                f"walking speeds must satisfy 0 < slow <= fast <= {MAX_WALKING_SPEED_M_S:g} m/s, "
                f"got {self.slow_m_s!r} and {self.fast_m_s!r}"
            )
            raise DomainError(message)


def walking_time(distance: Interval, speeds: SpeedRange) -> TimeRange:
    """``T = [d1 / v2, d2 / v1]``: the walk over ``distance`` (metres) at ``speeds``.

    Raises:
        DomainError: if a distance is negative.
    """
    if distance.start_m < 0:
        message = f"a walking distance cannot be negative, got {distance.start_m!r} m"
        raise DomainError(message)
    return TimeRange(distance.start_m / speeds.fast_m_s, distance.end_m / speeds.slow_m_s)


def margin(window_s: float, walk: TimeRange) -> TimeRange:
    """``M = w - T``: what remains of the window ``window_s`` after the walk.

    Raises:
        DomainError: if the window is not finite.
    """
    if not math.isfinite(window_s):
        message = f"the window must be finite, got {window_s!r}"
        raise DomainError(message)
    return TimeRange(window_s - walk.upper_s, window_s - walk.lower_s)


def state(margin_s: TimeRange) -> ConnectionState:
    """The state of a connection with the margin ``margin_s``."""
    if margin_s.lower_s >= 0:
        return ConnectionState.FITS
    if margin_s.upper_s < 0:
        return ConnectionState.TOO_SHORT
    return ConnectionState.DEPENDS

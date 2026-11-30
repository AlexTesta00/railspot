"""Whether a walk the map gives between two platforms is plausible (ADR-0025, D-0084).

Model
    A walk of length ``L`` between the platforms of two tracks whose nearest mapped points lie
    ``d`` apart in a straight line is plausible when

        ``L <= k * d + a``, with ``k`` = :data:`FACTOR` = 3 and ``a`` = :data:`ALLOWANCE_M` = 400 m.

    ``L`` is measured along the ground and ``d`` in the horizontal plane, both in metres. A walk
    joins a point of one platform to a point of the other, so ``L >= d`` whatever the map.

Why these values
    The factor admits the detours of a station, such as a concourse across the head of the
    platforms; the allowance admits walking along a platform to its stairs, its underpass or its
    head. Measured on every walk between two platforms of the eight pilot stations (Sprint 14
    report), the bound withholds no walk of six stations nor any shortest walk at Roma Termini; it
    withholds most walks at Napoli Centrale, whose map strings the platforms together end to end,
    and the longest step-free walks at Roma Termini. The Project Owner chose the values on those
    figures (D-0084).

Limits
    A check of the map, not a model of walking, and not validated on site: a real walk to a remote
    platform can exceed the bound and a wrong walk can stay within it. It only withholds a walk; it
    never shortens one, never adds a connection and says nothing about walking time.
"""

import math
from dataclasses import dataclass

from railspot_api.domain.errors import DomainError

FACTOR = 3.0
"""Times the distance between the platforms a plausible walk may measure, besides the allowance."""
ALLOWANCE_M = 400.0
"""Metres a plausible walk may add to :data:`FACTOR` times the distance between the platforms."""


@dataclass(frozen=True, slots=True)
class WalkCheck:
    """A walk between two platforms measured against the distance between them."""

    length_m: float
    """Length of the walk along the ground, in metres."""
    distance_m: float
    """Straight distance between the nearest mapped points of the two platforms, in metres."""

    def __post_init__(self) -> None:
        """Both lengths are finite and non-negative."""
        for name, value in (("walk length", self.length_m), ("distance", self.distance_m)):
            if not math.isfinite(value) or value < 0:
                message = (
                    f"the {name} must be a finite, non-negative number of metres, got {value!r}"
                )
                raise DomainError(message)

    @property
    def limit_m(self) -> float:
        """The longest plausible walk, ``FACTOR * distance + ALLOWANCE_M``, in metres."""
        return FACTOR * self.distance_m + ALLOWANCE_M

    @property
    def plausible(self) -> bool:
        """Whether the walk is no longer than :attr:`limit_m`."""
        return self.length_m <= self.limit_m

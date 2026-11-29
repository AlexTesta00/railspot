"""Platforms as one-dimensional axes along which trains stop.

Coordinate
    ``p``, in metres, runs along one platform edge (the side of a platform alongside one track)
    from its start, ``p = 0``, to its end, ``p = L``, the length passengers can use. Which physical
    end is the start is stated by the source of the platform. A train travels along the axis either
    towards increasing ``p`` or towards decreasing ``p``.

Sectors
    Many platforms are divided into lettered sectors, marked on signs, that help passengers find
    their coach. A sector is an interval of the axis with its label; sectors do not overlap.

Limits
    The axis is straight and one-dimensional, like the train model (ADR-0013). The platform's
    width and height, and the side of the track it lies on, belong to the station model.
"""

import itertools
import math
from dataclasses import dataclass
from enum import StrEnum

from railspot_api.domain.checks import require_text
from railspot_api.domain.errors import DomainError
from railspot_api.domain.intervals import Interval

MAX_PLATFORM_LENGTH_M = 2_000.0
"""Far longer than any passenger platform: larger values reveal unit or data errors."""


class Reach(StrEnum):
    """Where a stretch of the axis lies with respect to the platform."""

    WITHIN = "within"
    """Entirely on the platform."""
    PARTLY = "partly"
    """Partly on the platform and partly beyond one of its ends."""
    BEYOND = "beyond"
    """Entirely beyond the platform's ends."""


@dataclass(frozen=True, slots=True)
class Sector:
    """A labelled stretch of the platform, as marked on its signs."""

    label: str
    span: Interval

    def __post_init__(self) -> None:
        """A sector has a label."""
        require_text(self.label, "sector label")


@dataclass(frozen=True, slots=True)
class PlatformAxis:
    """A platform edge: its usable length and its sectors, ordered from its start."""

    length_m: float
    sectors: tuple[Sector, ...]

    def __post_init__(self) -> None:
        """The length is plausible; sectors lie on the platform, in order, without overlapping."""
        if not math.isfinite(self.length_m) or not 0 < self.length_m <= MAX_PLATFORM_LENGTH_M:
            message = (
                f"platform length must be a finite number in (0, {MAX_PLATFORM_LENGTH_M:g}] m, "
                f"got {self.length_m!r}"
            )
            raise DomainError(message)
        for sector in self.sectors:
            if not self.span.contains(sector.span):
                message = f"sector {sector.label!r} extends beyond the platform"
                raise DomainError(message)
        for before, after in itertools.pairwise(self.sectors):
            if after.span.start_m < before.span.end_m:
                message = (
                    f"sectors {before.label!r} and {after.label!r} overlap "
                    "or are not listed from the start of the platform"
                )
                raise DomainError(message)
        labels = [sector.label for sector in self.sectors]
        if len(labels) != len(set(labels)):
            message = "a sector label appears twice on the platform"
            raise DomainError(message)

    @property
    def span(self) -> Interval:
        """``[0, L]``: the positions on the platform."""
        return Interval(0.0, self.length_m)

    def reach(self, stretch: Interval) -> Reach:
        """Where ``stretch`` lies: within the platform, partly beyond an end, or beyond both."""
        if self.span.contains(stretch):
            return Reach.WITHIN
        return Reach.PARTLY if self.span.overlaps(stretch) else Reach.BEYOND

    def sectors_at(self, stretch: Interval) -> tuple[str, ...]:
        """Labels of the sectors ``stretch`` falls in, from the start of the platform.

        A sector counts when it shares a stretch of positive length with ``stretch`` or, when
        ``stretch`` is a single position, when it holds that position: a position on the boundary
        of two sectors is in both.
        """
        return tuple(
            sector.label
            for sector in self.sectors
            if sector.span.overlaps(stretch)
            or (stretch.width_m == 0 and sector.span.intersection(stretch) is not None)
        )

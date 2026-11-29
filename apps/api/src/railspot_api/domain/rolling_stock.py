"""Rolling stock: the geometry of cars and doors, and the catalogue of unit types.

Conventions
    Lengths are in metres. A car or unit has two ends, called A and B. Every longitudinal position
    inside a car is measured from its end A towards its end B. Sides are named as seen by an
    observer standing at end A and facing end B: ``left`` and ``right``.

Assumptions and limits
    Car lengths are lengths over couplers (or buffers), so the cars of a unit, placed end to end,
    make up its whole length with no gap. The model is one-dimensional: track curvature, platform
    gaps and coupler play are ignored, and door positions are their centre lines.
"""

import itertools
import math
from dataclasses import dataclass
from enum import StrEnum

from railspot_api.domain.checks import require_slug, require_text
from railspot_api.domain.errors import DomainError
from railspot_api.domain.provenance import Known, Sourced, sources_of

MAX_CAR_LENGTH_M = 40.0
"""Longer than any passenger car in Europe: larger values reveal unit or data errors."""
MAX_DOOR_WIDTH_M = 3.0
LENGTH_TOLERANCE_M = 0.1
"""How far the car lengths of a type may add up from its stated overall length (rounding)."""


class Side(StrEnum):
    """Side of a car, seen from its end A towards its end B."""

    LEFT = "left"
    RIGHT = "right"

    def opposite(self) -> Side:
        """The other side."""
        return Side.RIGHT if self is Side.LEFT else Side.LEFT


def _require_positive(value: float, what: str, maximum: float) -> None:
    if not math.isfinite(value) or not 0 < value <= maximum:
        message = f"{what} must be a finite number in (0, {maximum:g}] m, got {value!r}"
        raise DomainError(message)


@dataclass(frozen=True, slots=True)
class DoorGeometry:
    """A passenger door: its centre line, measured from end A of its car, and its clear width."""

    offset_m: float
    width_m: float
    sides: frozenset[Side]

    def __post_init__(self) -> None:
        """A door has a positive width and opens on at least one side."""
        if not math.isfinite(self.offset_m) or self.offset_m < 0:
            message = f"door offset must be a finite, non-negative distance, got {self.offset_m!r}"
            raise DomainError(message)
        _require_positive(self.width_m, "door width", MAX_DOOR_WIDTH_M)
        if not self.sides:
            message = "a door opens on at least one side"
            raise DomainError(message)


@dataclass(frozen=True, slots=True)
class CarGeometry:
    """A car: its length over couplers and its doors, ordered from end A."""

    length_m: float
    doors: tuple[DoorGeometry, ...]

    def __post_init__(self) -> None:
        """Doors lie inside the car, in order, and do not overlap on a side."""
        _require_positive(self.length_m, "car length", MAX_CAR_LENGTH_M)
        offsets = [door.offset_m for door in self.doors]
        if offsets != sorted(offsets):
            message = "doors must be listed from end A to end B"
            raise DomainError(message)
        for door in self.doors:
            if (
                door.offset_m - door.width_m / 2 < 0
                or door.offset_m + door.width_m / 2 > self.length_m
            ):
                message = f"the door at {door.offset_m} m does not fit in a {self.length_m} m car"
                raise DomainError(message)
        for side in Side:
            on_side = [door for door in self.doors if side in door.sides]
            for before, after in itertools.pairwise(on_side):
                if after.offset_m - after.width_m / 2 < before.offset_m + before.width_m / 2:
                    message = f"doors at {before.offset_m} m and {after.offset_m} m overlap"
                    raise DomainError(message)


@dataclass(frozen=True, slots=True)
class UnitGeometry:
    """A unit (trainset, coach or locomotive): its cars from end A to end B."""

    cars: tuple[CarGeometry, ...]

    def __post_init__(self) -> None:
        """A unit has at least one car."""
        if not self.cars:
            message = "a unit has at least one car"
            raise DomainError(message)

    @property
    def length_m(self) -> float:
        """Length over couplers: the sum of the car lengths."""
        return math.fsum(car.length_m for car in self.cars)


@dataclass(frozen=True, slots=True, kw_only=True)
class UnitType:
    """A type of the rolling-stock catalogue, each fact with its provenance or an unknown reason."""

    id: str
    name: Sourced[str]
    length: Sourced[float]
    """Overall length over couplers, in metres."""
    car_count: Sourced[int]
    cars: Sourced[UnitGeometry]
    """Car-by-car geometry, from end A."""
    wikidata: Sourced[str]

    def __post_init__(self) -> None:
        """Validate the id and that the known facts agree with each other."""
        require_slug(self.id, "rolling-stock type id")
        if isinstance(self.name, Known):
            require_text(self.name.value, f"name of type {self.id!r}")
        if isinstance(self.length, Known):
            _require_positive(self.length.value, f"length of type {self.id!r}", 1_000.0)
        if isinstance(self.car_count, Known) and self.car_count.value < 1:
            message = f"type {self.id!r} must have at least one car"
            raise DomainError(message)
        if not isinstance(self.cars, Known):
            return
        geometry = self.cars.value
        if isinstance(self.car_count, Known) and self.car_count.value != len(geometry.cars):
            message = f"type {self.id!r} has {len(geometry.cars)} cars, not {self.car_count.value}"
            raise DomainError(message)
        if isinstance(self.length, Known) and (
            abs(geometry.length_m - self.length.value) > LENGTH_TOLERANCE_M
        ):
            message = (
                f"cars of type {self.id!r} add up to {geometry.length_m} m, "
                f"not {self.length.value} m"
            )
            raise DomainError(message)

    def geometry(self) -> UnitGeometry | None:
        """The car-by-car geometry, when it is known."""
        return self.cars.value if isinstance(self.cars, Known) else None

    def sources(self) -> frozenset[str]:
        """Ids of every source behind the type's known values."""
        return sources_of(self.name, self.length, self.car_count, self.cars, self.wikidata)

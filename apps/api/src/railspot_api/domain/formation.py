"""Formations: units coupled in running order, and where each car and door is along the train.

Coordinate
    ``x``, in metres, is the distance from the front of the train, measured towards its rear along
    the direction of travel: the leading end of the first car is at ``x = 0`` and the rear end of
    the last car at ``x = L``, the length of the formation.

Formulas
    With cars in running order ``1 … n`` of lengths ``l_1 … l_n``, car ``k`` spans
    ``[s_k, s_k + l_k]`` where ``s_k = l_1 + … + l_(k-1)``. A door at offset ``a`` from end A of
    its car is centred at ``s_k + a`` when the car leads with end A, and at ``s_k + l_k - a`` when
    it leads with end B. Sides are given relative to the direction of travel: a car leading with
    end B swaps its left and right.

Reversal
    When a train changes direction its front becomes its rear: every position ``x`` becomes
    ``L - x`` and every side swaps. :meth:`Formation.reversed` is that operation; applied twice it
    returns the original formation.

Limits
    Positions are exact sums of the given lengths; their uncertainty (manufacturing tolerances,
    coupler play, stopping position) is modelled by the prediction engine, not here.
"""

import math
from dataclasses import dataclass
from enum import StrEnum

from railspot_api.domain.errors import DomainError
lazy from railspot_api.domain.rolling_stock import Side, UnitGeometry


class Orientation(StrEnum):
    """Which end of a unit leads in the direction of travel."""

    A_FIRST = "a-first"
    B_FIRST = "b-first"

    def flipped(self) -> Orientation:
        """The other orientation."""
        return Orientation.B_FIRST if self is Orientation.A_FIRST else Orientation.A_FIRST


@dataclass(frozen=True, slots=True)
class FormationUnit:
    """A unit of a formation: its geometry, its orientation and the coach number of each car.

    ``coach_numbers`` follows the unit's own car order, from its end A; ``None`` marks a car without
    a public number, such as a locomotive.
    """

    unit: UnitGeometry
    orientation: Orientation
    coach_numbers: tuple[str | None, ...]

    def __post_init__(self) -> None:
        """One coach number, or ``None``, per car."""
        if len(self.coach_numbers) != len(self.unit.cars):
            message = (
                f"{len(self.coach_numbers)} coach numbers for a unit of {len(self.unit.cars)} cars"
            )
            raise DomainError(message)
        for number in self.coach_numbers:
            if number is not None and not number.strip():
                message = "a coach number must not be blank"
                raise DomainError(message)


@dataclass(frozen=True, slots=True)
class PositionedDoor:
    """A door along the train: centre line, width and sides in the direction of travel."""

    centre_m: float
    width_m: float
    sides: frozenset[Side]


@dataclass(frozen=True, slots=True)
class PositionedCar:
    """A car along the train."""

    unit_index: int
    car_index: int
    """Index of the car in its unit's own order, from end A."""
    coach_number: str | None
    front_m: float
    rear_m: float
    orientation: Orientation
    doors: tuple[PositionedDoor, ...]
    """Doors from the front of the train to its rear."""


@dataclass(frozen=True, slots=True)
class Formation:
    """Units in running order, the first one at the front of the train."""

    units: tuple[FormationUnit, ...]

    def __post_init__(self) -> None:
        """A formation has units, and no coach number is used twice."""
        if not self.units:
            message = "a formation has at least one unit"
            raise DomainError(message)
        numbers = [n for unit in self.units for n in unit.coach_numbers if n is not None]
        if len(numbers) != len(set(numbers)):
            message = "a coach number appears twice in the formation"
            raise DomainError(message)

    @property
    def length_m(self) -> float:
        """Length of the formation over couplers."""
        return math.fsum(unit.unit.length_m for unit in self.units)

    def cars(self) -> tuple[PositionedCar, ...]:
        """Every car in running order, with its span and doors along the train."""
        positioned: list[PositionedCar] = []
        lengths: list[float] = []
        for unit_index, member in enumerate(self.units):
            order = list(range(len(member.unit.cars)))
            if member.orientation is Orientation.B_FIRST:
                order.reverse()
            for car_index in order:
                car = member.unit.cars[car_index]
                front = math.fsum(lengths)
                lengths.append(car.length_m)
                a_first = member.orientation is Orientation.A_FIRST
                doors = tuple(
                    PositionedDoor(
                        centre_m=front
                        + (door.offset_m if a_first else car.length_m - door.offset_m),
                        width_m=door.width_m,
                        sides=door.sides
                        if a_first
                        else frozenset(s.opposite() for s in door.sides),
                    )
                    for door in (car.doors if a_first else reversed(car.doors))
                )
                positioned.append(
                    PositionedCar(
                        unit_index=unit_index,
                        car_index=car_index,
                        coach_number=member.coach_numbers[car_index],
                        front_m=front,
                        rear_m=math.fsum(lengths),
                        orientation=member.orientation,
                        doors=doors,
                    )
                )
        return tuple(positioned)

    def coach(self, number: str) -> PositionedCar:
        """The car with the public coach ``number``.

        Raises:
            DomainError: if no car of the formation has that number.
        """
        for car in self.cars():
            if car.coach_number == number:
                return car
        message = f"no coach {number!r} in the formation"
        raise DomainError(message)

    def reversed(self) -> Formation:
        """The same train after a change of direction: last unit first, each one turned round."""
        return Formation(
            tuple(
                FormationUnit(unit.unit, unit.orientation.flipped(), unit.coach_numbers)
                for unit in reversed(self.units)
            )
        )

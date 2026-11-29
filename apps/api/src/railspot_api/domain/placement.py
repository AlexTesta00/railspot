"""Where the cars and doors of a train will be along a platform, and how certain that is.

Inputs
    A formation (ADR-0013), the axis of a platform edge (:mod:`railspot_api.domain.platform`) and
    a stopping position: the interval ``F = [f1, f2]`` of positions on the axis where the front of
    the train may come to rest, and the direction of travel ``d``, ``+1`` towards increasing ``p``
    and ``-1`` towards decreasing ``p``.

Formulas
    With the front at ``f``, the point ``x`` metres behind the front of the train is at
    ``p = f - d * x`` on the platform, whichever way the train travels. A stretch ``[a, b]`` of the
    train (a car, or a door of width ``w`` centred at ``c``: ``[c - w/2, c + w/2]``) therefore
    occupies ``[f + u, f + v]``, with ``[u, v] = [-b, -a]`` when ``d = +1`` and ``[a, b]`` when
    ``d = -1``. Over every ``f`` in ``F``:

    * the stretch *may* occupy ``[f1 + u, f2 + v]``, the union over ``F``, whose width is
      ``(b - a) + (f2 - f1)``;
    * it *certainly* occupies ``[f2 + u, f1 + v]``, the intersection over ``F``, which is empty when
      ``F`` is wider than the stretch.

    A door's centre line lies in ``[f1 - d * c, f2 - d * c]``. Sides are unchanged: they are given
    relative to the direction of travel (ADR-0013).

Hypotheses
    What is not known is enumerated, never weighted. A hypothesis is one formation with one
    stopping position, for example each orientation of a unit or each direction of arrival. A
    coach's possible positions are the union of its possible positions over the hypotheses; its
    certain positions are the intersection of its certain positions over all of them. No
    probability is attached to a hypothesis (ADR-0014).

Limits
    Results are as exact as their inputs: the stopping range ``F`` is the only uncertainty, and no
    tolerance is added for stopping accuracy, car lengths or coupler play. The model is
    one-dimensional (ADR-0013).
"""

from dataclasses import dataclass
from enum import StrEnum
lazy from collections.abc import Sequence

from railspot_api.domain.checks import require_text
from railspot_api.domain.errors import DomainError
from railspot_api.domain.intervals import Interval, union
lazy from railspot_api.domain.formation import Formation, PositionedDoor
lazy from railspot_api.domain.platform import PlatformAxis, Reach
lazy from railspot_api.domain.rolling_stock import Side


class Direction(StrEnum):
    """Direction of travel along the platform axis."""

    INCREASING = "increasing"
    DECREASING = "decreasing"

    @property
    def sign(self) -> int:
        """``d`` of the formulas: ``+1`` towards increasing positions, ``-1`` otherwise."""
        return 1 if self is Direction.INCREASING else -1

    def opposite(self) -> Direction:
        """The other direction."""
        return Direction.DECREASING if self is Direction.INCREASING else Direction.INCREASING


@dataclass(frozen=True, slots=True)
class StoppingPosition:
    """Where the front of the train may come to rest on the axis, and which way it travels."""

    front: Interval
    direction: Direction


@dataclass(frozen=True, slots=True)
class Hypothesis:
    """One formation with one stopping position, named for the passenger-facing answer."""

    label: str
    formation: Formation
    stop: StoppingPosition

    def __post_init__(self) -> None:
        """A hypothesis has a label."""
        require_text(self.label, "hypothesis label")


@dataclass(frozen=True, slots=True)
class DoorPlacement:
    """A door along the platform."""

    centre: Interval
    """Positions the door's centre line may have."""
    width_m: float
    sides: frozenset[Side]
    """Sides it opens on, relative to the direction of travel."""
    reach: Reach
    """Whether the door is on the platform wherever the train stops within the range."""
    sectors: tuple[str, ...]
    """Sectors its centre line may be in."""


@dataclass(frozen=True, slots=True)
class CarPlacement:
    """A car along the platform."""

    unit_index: int
    car_index: int
    coach_number: str | None
    possible: Interval
    """Every position the car may occupy."""
    certain: Interval | None
    """Positions the car occupies wherever the train stops within the range; ``None`` if none."""
    reach: Reach
    sectors: tuple[str, ...]
    """Sectors the car may occupy."""
    doors: tuple[DoorPlacement, ...]
    """Doors from the front of the train to its rear."""


@dataclass(frozen=True, slots=True)
class HypothesisPlacement:
    """Every car of one hypothesis along the platform."""

    label: str
    stop: StoppingPosition
    cars: tuple[CarPlacement, ...]
    """Cars from the front of the train to its rear."""


@dataclass(frozen=True, slots=True)
class CoachPositions:
    """Where a coach may be, and certainly is, over all the hypotheses."""

    coach_number: str
    possible: tuple[Interval, ...]
    """Positions the coach may occupy under some hypothesis, as ordered, disjoint intervals."""
    certain: Interval | None
    """Positions the coach occupies under every hypothesis wherever the train stops; ``None`` if
    there are none, or if some hypothesis has no such coach."""
    hypotheses: tuple[str, ...]
    """Labels of the hypotheses in which the coach is part of the train."""


@dataclass(frozen=True, slots=True)
class Placement:
    """A train along a platform: every hypothesis, and every coach over all of them."""

    platform: PlatformAxis
    hypotheses: tuple[HypothesisPlacement, ...]
    coaches: tuple[CoachPositions, ...]
    """Coaches in running order of the first hypothesis that has them."""

    def coach(self, number: str) -> CoachPositions:
        """The positions of the coach with the public ``number``.

        Raises:
            DomainError: if no hypothesis has a coach with that number.
        """
        for coach in self.coaches:
            if coach.coach_number == number:
                return coach
        message = f"no coach {number!r} in any hypothesis"
        raise DomainError(message)


def sweep(stretch: Interval, stop: StoppingPosition) -> tuple[Interval, Interval | None]:
    """Where a stretch ``[a, b]`` of the train may be, and certainly is, along the platform.

    Returns:
        The possible positions ``[f1 + u, f2 + v]`` and the certain positions
        ``[f2 + u, f1 + v]``, or ``None`` when there are no certain positions (module formulas).
    """
    a, b = stretch.start_m, stretch.end_m
    u, v = (-b, -a) if stop.direction is Direction.INCREASING else (a, b)
    f1, f2 = stop.front.start_m, stop.front.end_m
    certain_start, certain_end = f2 + u, f1 + v
    certain = Interval(certain_start, certain_end) if certain_start <= certain_end else None
    return Interval(f1 + u, f2 + v), certain


def _door(door: PositionedDoor, stop: StoppingPosition, platform: PlatformAxis) -> DoorPlacement:
    centre, _ = sweep(Interval.point(door.centre_m), stop)
    half = door.width_m / 2
    extent, _ = sweep(Interval(door.centre_m - half, door.centre_m + half), stop)
    return DoorPlacement(
        centre=centre,
        width_m=door.width_m,
        sides=door.sides,
        reach=platform.reach(extent),
        sectors=platform.sectors_at(centre),
    )


def place(hypothesis: Hypothesis, platform: PlatformAxis) -> HypothesisPlacement:
    """Every car and door of the hypothesis's formation along ``platform``."""
    stop = hypothesis.stop
    cars: list[CarPlacement] = []
    for car in hypothesis.formation.cars():
        possible, certain = sweep(Interval(car.front_m, car.rear_m), stop)
        cars.append(
            CarPlacement(
                unit_index=car.unit_index,
                car_index=car.car_index,
                coach_number=car.coach_number,
                possible=possible,
                certain=certain,
                reach=platform.reach(possible),
                sectors=platform.sectors_at(possible),
                doors=tuple(_door(door, stop, platform) for door in car.doors),
            )
        )
    return HypothesisPlacement(label=hypothesis.label, stop=stop, cars=tuple(cars))


def _common(stretches: Sequence[Interval | None]) -> Interval | None:
    """The positions every one of ``stretches`` holds, or ``None``."""
    common = stretches[0]
    for stretch in stretches[1:]:
        if common is None or stretch is None:
            return None
        common = common.intersection(stretch)
    return common


def predict(hypotheses: Sequence[Hypothesis], platform: PlatformAxis) -> Placement:
    """Place every hypothesis along ``platform`` and summarise each coach over all of them.

    Raises:
        DomainError: if there is no hypothesis, or two hypotheses share a label.
    """
    if not hypotheses:
        message = "a placement needs at least one hypothesis"
        raise DomainError(message)
    labels = [hypothesis.label for hypothesis in hypotheses]
    if len(labels) != len(set(labels)):
        message = "two hypotheses share a label"
        raise DomainError(message)
    placed = tuple(place(hypothesis, platform) for hypothesis in hypotheses)
    found: dict[str, list[tuple[str, CarPlacement]]] = {}
    for result in placed:
        for car in result.cars:
            if car.coach_number is not None:
                found.setdefault(car.coach_number, []).append((result.label, car))
    coaches = tuple(
        CoachPositions(
            coach_number=number,
            possible=union(car.possible for _, car in cars),
            certain=_common([car.certain for _, car in cars]) if len(cars) == len(placed) else None,
            hypotheses=tuple(label for label, _ in cars),
        )
        for number, cars in found.items()
    )
    return Placement(platform=platform, hypotheses=placed, coaches=coaches)

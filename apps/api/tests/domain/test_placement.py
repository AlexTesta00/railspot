import itertools
import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.errors import DomainError
from railspot_api.domain.formation import Formation, FormationUnit, Orientation
from railspot_api.domain.intervals import Interval
from railspot_api.domain.placement import (
    CarPlacement,
    Direction,
    Hypothesis,
    StoppingPosition,
    place,
    predict,
)
from railspot_api.domain.platform import PlatformAxis, Reach, Sector
from railspot_api.domain.rolling_stock import CarGeometry, DoorGeometry, Side, UnitGeometry
from train_testing import BOTH, LEFT, formations

PLATFORM = PlatformAxis(
    400.0,
    tuple(Sector(label, Interval(50.0 * i, 50.0 * (i + 1))) for i, label in enumerate("ABCDEFGH")),
)
TOLERANCE = 1e-9
CAR = CarGeometry(20.0, (DoorGeometry(5.0, 1.0, BOTH), DoorGeometry(15.0, 1.0, LEFT)))
TWO_CARS = Formation((FormationUnit(UnitGeometry((CAR, CAR)), Orientation.A_FIRST, ("1", "2")),))


def _close(actual: Interval | None, expected: Interval | None) -> bool:
    """Equal up to rounding; a single position and no position are equal at the boundary.

    When the stopping range is exactly as wide as a car, its certain positions shrink to one
    position, which rounding can turn into none.
    """
    if actual is None or expected is None:
        other = expected if actual is None else actual
        return other is None or other.width_m <= TOLERANCE
    return math.isclose(actual.start_m, expected.start_m, abs_tol=TOLERANCE) and math.isclose(
        actual.end_m, expected.end_m, abs_tol=TOLERANCE
    )


def _within(inner: Interval, outer: Interval) -> bool:
    return inner.start_m >= outer.start_m - TOLERANCE and inner.end_m <= outer.end_m + TOLERANCE


def _cars(formation: Formation, stop: StoppingPosition) -> tuple[CarPlacement, ...]:
    return place(Hypothesis("only", formation, stop), PLATFORM).cars


def _axis_sides(sides: frozenset[Side], direction: Direction) -> frozenset[Side]:
    """Sides as seen looking towards increasing positions of the platform axis."""
    if direction is Direction.INCREASING:
        return sides
    return frozenset(side.opposite() for side in sides)


def test_directions() -> None:
    assert (Direction.INCREASING.sign, Direction.DECREASING.sign) == (1, -1)
    assert Direction.INCREASING.opposite() is Direction.DECREASING
    assert Direction.DECREASING.opposite() is Direction.INCREASING


def test_the_front_of_the_train_leads_in_both_directions() -> None:
    towards_end = _cars(TWO_CARS, StoppingPosition(Interval.point(100.0), Direction.INCREASING))
    towards_start = _cars(TWO_CARS, StoppingPosition(Interval.point(100.0), Direction.DECREASING))

    assert [car.possible for car in towards_end] == [Interval(80.0, 100.0), Interval(60.0, 80.0)]
    assert [car.possible for car in towards_start] == [
        Interval(100.0, 120.0),
        Interval(120.0, 140.0),
    ]
    assert [door.centre for door in towards_end[0].doors] == [
        Interval.point(95.0),
        Interval.point(85.0),
    ]
    assert [door.sides for door in towards_end[0].doors] == [BOTH, LEFT]


def test_a_stopping_range_wider_than_a_car_leaves_no_certain_position() -> None:
    cars = _cars(TWO_CARS, StoppingPosition(Interval(100.0, 125.0), Direction.INCREASING))

    assert cars[0].possible == Interval(80.0, 125.0)
    assert cars[0].certain is None
    assert cars[0].sectors == ("B", "C")


def test_a_hypothesis_needs_a_label() -> None:
    with pytest.raises(DomainError, match="hypothesis label"):
        Hypothesis(" ", TWO_CARS, StoppingPosition(Interval.point(0.0), Direction.INCREASING))


def test_a_placement_needs_distinct_hypotheses() -> None:
    stop = StoppingPosition(Interval.point(100.0), Direction.INCREASING)
    with pytest.raises(DomainError, match="at least one hypothesis"):
        predict([], PLATFORM)
    with pytest.raises(DomainError, match="share a label"):
        predict([Hypothesis("same", TWO_CARS, stop), Hypothesis("same", TWO_CARS, stop)], PLATFORM)


def test_unknown_coaches_are_reported() -> None:
    stop = StoppingPosition(Interval.point(100.0), Direction.INCREASING)
    with pytest.raises(DomainError, match="no coach '9'"):
        predict([Hypothesis("only", TWO_CARS, stop)], PLATFORM).coach("9")


def test_a_coach_missing_from_a_hypothesis_has_no_certain_position() -> None:
    renumbered = Formation(
        (FormationUnit(UnitGeometry((CAR, CAR)), Orientation.A_FIRST, ("1", None)),)
    )
    stop = StoppingPosition(Interval(100.0, 102.0), Direction.INCREASING)

    placement = predict(
        [Hypothesis("as-booked", TWO_CARS, stop), Hypothesis("renumbered", renumbered, stop)],
        PLATFORM,
    )

    assert placement.coach("1").certain == Interval(82.0, 100.0)
    assert placement.coach("2").hypotheses == ("as-booked",)
    assert placement.coach("2").certain is None
    assert placement.coach("2").possible == (Interval(60.0, 82.0),)


fronts = st.floats(-100.0, 500.0)


@st.composite
def stops(draw: st.DrawFn) -> StoppingPosition:
    start = draw(fronts)
    width = draw(st.floats(0.0, 40.0))
    return StoppingPosition(Interval(start, start + width), draw(st.sampled_from(Direction)))


@given(formations(), fronts, st.sampled_from(Direction))
def test_an_exact_stop_places_cars_end_to_end(
    formation: Formation, front: float, direction: Direction
) -> None:
    cars = _cars(formation, StoppingPosition(Interval.point(front), direction))

    for car, positioned in zip(cars, formation.cars(), strict=True):
        assert _close(car.certain, car.possible)
        assert math.isclose(
            car.possible.width_m, positioned.rear_m - positioned.front_m, abs_tol=TOLERANCE
        )
    for ahead, behind in itertools.pairwise(cars):
        if direction is Direction.INCREASING:
            assert math.isclose(behind.possible.end_m, ahead.possible.start_m, abs_tol=TOLERANCE)
        else:
            assert math.isclose(behind.possible.start_m, ahead.possible.end_m, abs_tol=TOLERANCE)
    lead = cars[0].possible
    assert math.isclose(
        lead.end_m if direction is Direction.INCREASING else lead.start_m, front, abs_tol=TOLERANCE
    )


@given(formations(), stops())
def test_the_stopping_range_widens_possible_positions_and_narrows_certain_ones(
    formation: Formation, stop: StoppingPosition
) -> None:
    spread = stop.front.width_m
    for car, positioned in zip(_cars(formation, stop), formation.cars(), strict=True):
        length = positioned.rear_m - positioned.front_m
        assert math.isclose(car.possible.width_m, length + spread, abs_tol=TOLERANCE)
        if spread < length - TOLERANCE:
            assert car.certain is not None
            assert math.isclose(car.certain.width_m, length - spread, abs_tol=TOLERANCE)
        elif spread > length + TOLERANCE:
            assert car.certain is None


@given(formations(), stops(), st.floats(0.0, 1.0))
def test_every_stop_in_the_range_lies_between_certain_and_possible_positions(
    formation: Formation, stop: StoppingPosition, fraction: float
) -> None:
    front = min(stop.front.start_m + fraction * stop.front.width_m, stop.front.end_m)
    exact = _cars(formation, StoppingPosition(Interval.point(front), stop.direction))

    for car, actual in zip(_cars(formation, stop), exact, strict=True):
        assert _within(actual.possible, car.possible)
        if car.certain is not None:
            assert _within(car.certain, actual.possible)
        for door, actual_door in zip(car.doors, actual.doors, strict=True):
            assert _within(actual_door.centre, door.centre)


@given(formations(), stops(), st.floats(-200.0, 200.0))
def test_moving_the_stopping_range_moves_every_position(
    formation: Formation, stop: StoppingPosition, offset: float
) -> None:
    moved = StoppingPosition(stop.front.shifted(offset), stop.direction)

    for car, shifted in zip(_cars(formation, stop), _cars(formation, moved), strict=True):
        assert _close(shifted.possible, car.possible.shifted(offset))
        assert _close(shifted.certain, None if car.certain is None else car.certain.shifted(offset))
        for door, shifted_door in zip(car.doors, shifted.doors, strict=True):
            assert _close(shifted_door.centre, door.centre.shifted(offset))


def _mirrored(interval: Interval | None, about: float) -> Interval | None:
    if interval is None:
        return None
    return Interval(about - interval.end_m, about - interval.start_m)


@given(formations(), stops())
def test_the_opposite_direction_mirrors_positions_about_the_stopping_range(
    formation: Formation, stop: StoppingPosition
) -> None:
    other = StoppingPosition(stop.front, stop.direction.opposite())
    about = stop.front.start_m + stop.front.end_m

    for car, mirror in zip(_cars(formation, stop), _cars(formation, other), strict=True):
        assert _close(mirror.possible, _mirrored(car.possible, about))
        assert _close(mirror.certain, _mirrored(car.certain, about))
        for door, mirror_door in zip(car.doors, mirror.doors, strict=True):
            assert _close(mirror_door.centre, _mirrored(door.centre, about))
            assert mirror_door.sides == door.sides


@given(formations(), stops())
def test_a_reversed_train_travelling_back_occupies_the_same_places(
    formation: Formation, stop: StoppingPosition
) -> None:
    """ADR-0013's reversal and the placement agree: same cars, places and physical door sides."""
    shift = -stop.direction.sign * formation.length_m
    back = StoppingPosition(stop.front.shifted(shift), stop.direction.opposite())
    last = len(formation.units) - 1
    reversed_cars = {
        (last - car.unit_index, car.car_index): car for car in _cars(formation.reversed(), back)
    }

    for car in _cars(formation, stop):
        twin = reversed_cars[car.unit_index, car.car_index]
        assert _close(twin.possible, car.possible)
        assert _close(twin.certain, car.certain)
        doors = sorted(car.doors, key=lambda door: door.centre.start_m)
        twins = sorted(twin.doors, key=lambda door: door.centre.start_m)
        for door, twin_door in zip(doors, twins, strict=True):
            assert _close(twin_door.centre, door.centre)
            assert _axis_sides(twin_door.sides, back.direction) == _axis_sides(
                door.sides, stop.direction
            )


@given(formations(), stops(), st.floats(0.0, 20.0), st.floats(0.0, 20.0))
def test_a_wider_stopping_range_never_adds_certainty(
    formation: Formation, stop: StoppingPosition, before: float, after: float
) -> None:
    front = Interval(stop.front.start_m - before, stop.front.end_m + after)
    wider = StoppingPosition(front, stop.direction)

    for car, loose in zip(_cars(formation, stop), _cars(formation, wider), strict=True):
        assert _within(car.possible, loose.possible)
        if loose.certain is not None:
            assert car.certain is not None
            assert _within(loose.certain, car.certain)


@given(formations(), stops())
def test_doors_share_the_reach_of_a_car_that_is_wholly_on_or_off_the_platform(
    formation: Formation, stop: StoppingPosition
) -> None:
    for car in _cars(formation, stop):
        if car.reach is not Reach.PARTLY:
            assert all(door.reach is car.reach for door in car.doors)


@given(formations(), st.lists(stops(), min_size=1, max_size=3))
def test_coach_positions_summarise_every_hypothesis(
    formation: Formation, alternatives: list[StoppingPosition]
) -> None:
    hypotheses = [Hypothesis(f"h{index}", formation, s) for index, s in enumerate(alternatives)]

    placement = predict(hypotheses, PLATFORM)

    numbered = [car for car in formation.cars() if car.coach_number is not None]
    assert [coach.coach_number for coach in placement.coaches] == [
        car.coach_number for car in numbered
    ]
    for coach in placement.coaches:
        assert coach.hypotheses == tuple(h.label for h in hypotheses)
        for result in placement.hypotheses:
            car = next(c for c in result.cars if c.coach_number == coach.coach_number)
            assert any(_within(car.possible, part) for part in coach.possible)
            if coach.certain is not None:
                assert car.certain is not None
                assert _within(coach.certain, car.certain)

import itertools
import math
import re
from datetime import UTC, datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.errors import DomainError
from railspot_api.domain.formation import Formation, FormationUnit, Orientation
from railspot_api.domain.provenance import Known, Provenance, Status, Unknown
from railspot_api.domain.rolling_stock import (
    CarGeometry,
    DoorGeometry,
    Side,
    UnitGeometry,
    UnitType,
)

BOTH = frozenset({Side.LEFT, Side.RIGHT})
LEFT = frozenset({Side.LEFT})
RIGHT = frozenset({Side.RIGHT})
# The worked example of data/fixtures/formations/synthetic-two-units.json, computed by hand.
UNIT = UnitGeometry(
    (
        CarGeometry(20.0, (DoorGeometry(2.0, 1.0, BOTH), DoorGeometry(18.0, 1.0, LEFT))),
        CarGeometry(25.0, (DoorGeometry(12.5, 1.3, RIGHT),)),
    )
)
FORMATION = Formation(
    (
        FormationUnit(UNIT, Orientation.A_FIRST, ("1", "2")),
        FormationUnit(UNIT, Orientation.B_FIRST, ("3", "4")),
    )
)
WIKIDATA = Provenance(
    source="wikidata", retrieved_at=datetime(2026, 11, 29, tzinfo=UTC), status=Status.OBSERVED
)


def _doors(formation: Formation, coach: str) -> list[tuple[float, frozenset[Side]]]:
    return [(door.centre_m, door.sides) for door in formation.coach(coach).doors]


def test_the_worked_example() -> None:
    assert FORMATION.length_m == 90.0
    assert [(car.coach_number, car.front_m, car.rear_m) for car in FORMATION.cars()] == [
        ("1", 0.0, 20.0),
        ("2", 20.0, 45.0),
        ("4", 45.0, 70.0),
        ("3", 70.0, 90.0),
    ]
    assert _doors(FORMATION, "1") == [(2.0, BOTH), (18.0, LEFT)]
    assert _doors(FORMATION, "2") == [(32.5, RIGHT)]
    assert _doors(FORMATION, "4") == [(57.5, LEFT)]
    assert _doors(FORMATION, "3") == [(72.0, RIGHT), (88.0, BOTH)]


def test_the_worked_example_after_a_change_of_direction() -> None:
    reversed_formation = FORMATION.reversed()

    assert [car.coach_number for car in reversed_formation.cars()] == ["3", "4", "2", "1"]
    assert _doors(reversed_formation, "1") == [(72.0, RIGHT), (88.0, BOTH)]
    assert _doors(reversed_formation, "3") == [(2.0, BOTH), (18.0, LEFT)]
    assert reversed_formation.reversed() == FORMATION


IMPOSSIBLE: list[tuple[object, str]] = [
    (lambda: DoorGeometry(-0.1, 1.0, BOTH), "non-negative"),
    (lambda: DoorGeometry(1.0, 0.0, BOTH), "door width"),
    (lambda: DoorGeometry(1.0, 1.0, frozenset()), "at least one side"),
    (lambda: CarGeometry(0.0, ()), "car length"),
    (lambda: CarGeometry(45.0, ()), "car length"),
    (
        lambda: CarGeometry(20.0, (DoorGeometry(5.0, 1.0, LEFT), DoorGeometry(2.0, 1.0, LEFT))),
        "from end A",
    ),
    (lambda: CarGeometry(20.0, (DoorGeometry(19.8, 1.0, LEFT),)), "does not fit"),
    (
        lambda: CarGeometry(20.0, (DoorGeometry(5.0, 1.0, LEFT), DoorGeometry(5.5, 1.0, LEFT))),
        "overlap",
    ),
    (lambda: UnitGeometry(()), "at least one car"),
    (lambda: FormationUnit(UNIT, Orientation.A_FIRST, ("1",)), "1 coach numbers"),
    (lambda: FormationUnit(UNIT, Orientation.A_FIRST, ("1", " ")), "blank"),
    (lambda: Formation(()), "at least one unit"),
    (
        lambda: Formation(
            (
                FormationUnit(UNIT, Orientation.A_FIRST, ("1", "2")),
                FormationUnit(UNIT, Orientation.A_FIRST, ("2", None)),
            )
        ),
        "appears twice",
    ),
]


@pytest.mark.parametrize(
    ("factory", "message"),
    IMPOSSIBLE,
    ids=[f"{index}-{message}" for index, (_, message) in enumerate(IMPOSSIBLE)],
)
def test_impossible_geometry_is_rejected(factory: object, message: str) -> None:
    with pytest.raises(DomainError, match=message):
        factory()  # type: ignore[operator] # The cases are callables.


def test_doors_on_opposite_sides_may_share_a_position() -> None:
    car = CarGeometry(20.0, (DoorGeometry(5.0, 1.0, LEFT), DoorGeometry(5.0, 1.0, RIGHT)))

    assert len(car.doors) == 2


def test_unknown_coaches_are_reported() -> None:
    with pytest.raises(DomainError, match="no coach '9'"):
        FORMATION.coach("9")


def test_locomotives_have_no_coach_number() -> None:
    formation = Formation((FormationUnit(UNIT, Orientation.A_FIRST, (None, "1")),))

    assert [car.coach_number for car in formation.cars()] == [None, "1"]


def _type(**overrides: object) -> UnitType:
    fields: dict[str, object] = {
        "id": "synthetic-unit",
        "name": Known("Synthetic unit", WIKIDATA),
        "length": Known(45.0, WIKIDATA),
        "car_count": Known(2, WIKIDATA),
        "cars": Known(UNIT, WIKIDATA),
        "wikidata": Known("Q1", WIKIDATA),
    } | overrides
    return UnitType(**fields)  # type: ignore[arg-type] # Overrides are test inputs.


def test_catalogue_types_check_their_facts_against_each_other() -> None:
    assert _type().geometry() == UNIT
    assert _type(length=Known(45.05, WIKIDATA)).geometry() == UNIT
    assert _type(cars=Unknown("Not published.")).geometry() is None
    assert _type().sources() == {"wikidata"}
    with pytest.raises(DomainError, match="has 2 cars, not 3"):
        _type(car_count=Known(3, WIKIDATA))
    with pytest.raises(DomainError, match=re.escape("add up to 45.0 m, not 46.0 m")):
        _type(length=Known(46.0, WIKIDATA))
    with pytest.raises(DomainError, match="at least one car"):
        _type(car_count=Known(0, WIKIDATA), cars=Unknown("Not published."))
    with pytest.raises(DomainError, match="length of type"):
        _type(length=Known(-1.0, WIKIDATA), cars=Unknown("Not published."))
    with pytest.raises(DomainError, match="kebab-case"):
        _type(id="Synthetic")
    with pytest.raises(DomainError, match="must not be empty"):
        _type(name=Known(" ", WIKIDATA))


@st.composite
def cars(draw: st.DrawFn) -> CarGeometry:
    length = draw(st.floats(5.0, 30.0))
    count = draw(st.integers(0, 4))
    spacing = length / (count + 1)
    width = min(1.4, spacing / 2)
    sides = st.sampled_from([LEFT, RIGHT, BOTH])
    return CarGeometry(
        length,
        tuple(DoorGeometry(spacing * (i + 1), width, draw(sides)) for i in range(count)),
    )


@st.composite
def formations(draw: st.DrawFn) -> Formation:
    units = draw(st.lists(st.lists(cars(), min_size=1, max_size=4), min_size=1, max_size=3))
    members: list[FormationUnit] = []
    number = 0
    for unit_cars in units:
        numbers: list[str | None] = []
        for _ in unit_cars:
            number += 1
            numbers.append(str(number) if draw(st.booleans()) else None)
        members.append(
            FormationUnit(
                UnitGeometry(tuple(unit_cars)),
                draw(st.sampled_from(Orientation)),
                tuple(numbers),
            )
        )
    return Formation(tuple(members))


@given(formations())
def test_cars_are_contiguous_and_doors_lie_in_their_car(formation: Formation) -> None:
    positioned = formation.cars()

    assert positioned[0].front_m == 0.0
    assert math.isclose(positioned[-1].rear_m, formation.length_m, abs_tol=1e-9)
    for before, after in itertools.pairwise(positioned):
        assert before.rear_m == after.front_m
    for car in positioned:
        centres = [door.centre_m for door in car.doors]
        assert centres == sorted(centres)
        assert all(car.front_m <= centre <= car.rear_m for centre in centres)


@given(formations())
def test_reversal_mirrors_every_door_and_is_an_involution(formation: Formation) -> None:
    length = formation.length_m
    reversed_cars = {(c.unit_index, c.car_index): c for c in formation.reversed().cars()}
    units = len(formation.units)

    assert formation.reversed().reversed() == formation
    for car in formation.cars():
        mirror = reversed_cars[units - 1 - car.unit_index, car.car_index]
        assert math.isclose(mirror.front_m, length - car.rear_m, abs_tol=1e-9)
        expected = sorted(
            (length - door.centre_m, frozenset(side.opposite() for side in door.sides))
            for door in car.doors
        )
        actual = sorted((door.centre_m, door.sides) for door in mirror.doors)
        assert [side for _, side in actual] == [side for _, side in expected]
        for (got, _), (want, _) in zip(actual, expected, strict=True):
            assert math.isclose(got, want, abs_tol=1e-9)


@given(formations(), formations())
def test_coupling_shifts_the_second_formation_by_the_length_of_the_first(
    first: Formation, second: Formation
) -> None:
    offset = len([n for u in first.units for n in u.coach_numbers if n is not None])
    renumbered = Formation(
        tuple(
            FormationUnit(
                unit.unit,
                unit.orientation,
                tuple(
                    None if n is None else f"{int(n) + offset + 1000}" for n in unit.coach_numbers
                ),
            )
            for unit in second.units
        )
    )
    coupled = Formation((*first.units, *renumbered.units)).cars()
    alone = renumbered.cars()

    tail = coupled[len(first.cars()) :]
    for joined, single in zip(tail, alone, strict=True):
        assert math.isclose(joined.front_m, single.front_m + first.length_m, abs_tol=1e-9)
        for door, reference in zip(joined.doors, single.doors, strict=True):
            assert math.isclose(door.centre_m, reference.centre_m + first.length_m, abs_tol=1e-9)
            assert door.sides == reference.sides


def test_a_type_may_be_known_by_its_identity_only() -> None:
    unknown = Unknown("No source RailSpot may use states it.")

    identity_only = _type(name=unknown, length=unknown, car_count=unknown, cars=unknown)

    assert identity_only.geometry() is None
    assert identity_only.sources() == {"wikidata"}

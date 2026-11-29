"""The synthetic formation fixture: the model reproduces the positions worked out by hand."""

import math

import pytest

from railspot_api.domain.rolling_stock import Side
from train_testing import fixture, synthetic_formations

DOCUMENT = fixture("formations/synthetic-two-units.json")
FORMATIONS = synthetic_formations(DOCUMENT)


def test_the_fixture_is_synthetic() -> None:
    assert DOCUMENT["nature"] == "synthetic"


@pytest.mark.parametrize(
    "expected",
    DOCUMENT["expected"],
    ids=[
        f"{e['formation']}-coach-{e['coach']}{'-reversed' if e['reversed'] else ''}"
        for e in DOCUMENT["expected"]
    ],
)
def test_positions_match_the_worked_example(expected: dict[str, object]) -> None:
    formation = FORMATIONS[str(expected["formation"])]
    if expected["reversed"]:
        formation = formation.reversed()

    car = formation.coach(str(expected["coach"]))

    assert math.isclose(car.front_m, float(expected["front_m"]))  # type: ignore[arg-type] # JSON numbers.
    assert math.isclose(car.rear_m, float(expected["rear_m"]))  # type: ignore[arg-type] # JSON numbers.
    doors = expected["doors"]
    assert isinstance(doors, list)
    assert [(door.centre_m, door.sides) for door in car.doors] == [
        (float(door["centre_m"]), frozenset(Side(side) for side in door["sides"])) for door in doors
    ]

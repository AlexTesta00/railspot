"""The synthetic formation fixture: the model reproduces the positions worked out by hand."""

import json
import math
from pathlib import Path

import pytest

from railspot_api.domain.formation import Formation, FormationUnit, Orientation
from railspot_api.domain.rolling_stock import CarGeometry, DoorGeometry, Side, UnitGeometry

FIXTURE = Path(__file__).resolve().parents[4] / "data/fixtures/formations/synthetic-two-units.json"
DOCUMENT = json.loads(FIXTURE.read_text(encoding="utf-8"))


def _unit(geometry: dict[str, list[dict[str, object]]]) -> UnitGeometry:
    return UnitGeometry(
        tuple(
            CarGeometry(
                float(car["length_m"]),  # type: ignore[arg-type] # JSON numbers.
                tuple(
                    DoorGeometry(
                        float(door["offset_m"]),
                        float(door["width_m"]),
                        frozenset(Side(side) for side in door["sides"]),
                    )
                    for door in car["doors"]  # type: ignore[attr-defined] # JSON arrays.
                ),
            )
            for car in geometry["cars"]
        )
    )


UNITS = {unit["id"]: _unit(unit["geometry"]) for unit in DOCUMENT["units"]}
FORMATIONS = {
    formation["id"]: Formation(
        tuple(
            FormationUnit(
                UNITS[member["unit"]],
                Orientation(member["orientation"]),
                tuple(member["coach_numbers"]),
            )
            for member in formation["units"]
        )
    )
    for formation in DOCUMENT["formations"]
}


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

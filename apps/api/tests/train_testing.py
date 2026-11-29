"""Helpers shared by the train-geometry tests: Hypothesis strategies and the synthetic fixtures.

Imported by the test modules through the ``pythonpath`` setting of pytest (``pyproject.toml``).
"""

import json
from pathlib import Path
from typing import Any

from hypothesis import strategies as st

from railspot_api.domain.formation import Formation, FormationUnit, Orientation
from railspot_api.domain.rolling_stock import CarGeometry, DoorGeometry, Side, UnitGeometry

BOTH = frozenset({Side.LEFT, Side.RIGHT})
LEFT = frozenset({Side.LEFT})
RIGHT = frozenset({Side.RIGHT})
FIXTURES = Path(__file__).resolve().parents[3] / "data/fixtures"


def fixture(relative: str) -> Any:  # noqa: ANN401 # JSON documents have no static shape.
    """The synthetic fixture at ``relative`` under ``data/fixtures``."""
    return json.loads((FIXTURES / relative).read_text(encoding="utf-8"))


def _unit(geometry: Any) -> UnitGeometry:  # noqa: ANN401 # JSON documents have no static shape.
    return UnitGeometry(
        tuple(
            CarGeometry(
                float(car["length_m"]),
                tuple(
                    DoorGeometry(
                        float(door["offset_m"]),
                        float(door["width_m"]),
                        frozenset(Side(side) for side in door["sides"]),
                    )
                    for door in car["doors"]
                ),
            )
            for car in geometry["cars"]
        )
    )


def synthetic_formations(document: Any) -> dict[str, Formation]:  # noqa: ANN401 # JSON.
    """The formations of a synthetic formation fixture, by id."""
    units = {unit["id"]: _unit(unit["geometry"]) for unit in document["units"]}
    return {
        formation["id"]: Formation(
            tuple(
                FormationUnit(
                    units[member["unit"]],
                    Orientation(member["orientation"]),
                    tuple(member["coach_numbers"]),
                )
                for member in formation["units"]
            )
        )
        for formation in document["formations"]
    }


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

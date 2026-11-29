"""The synthetic placement fixture: the engine reproduces the positions worked out by hand."""

import math
from typing import Any

import pytest

from railspot_api.domain.intervals import Interval
from railspot_api.domain.placement import Direction, Hypothesis, StoppingPosition, predict
from railspot_api.domain.platform import PlatformAxis, Reach, Sector
from train_testing import fixture, synthetic_formations

DOCUMENT = fixture("placements/synthetic-short-platform.json")
FORMATIONS = synthetic_formations(fixture(f"placements/{DOCUMENT['formation_fixture']}"))


def _interval(value: Any) -> Interval:  # noqa: ANN401 # JSON documents have no static shape.
    return Interval(float(value["start_m"]), float(value["end_m"]))


def _matches(actual: Interval | None, expected: Any) -> bool:  # noqa: ANN401 # JSON.
    if expected is None or actual is None:
        return actual is None and expected is None
    want = _interval(expected)
    return math.isclose(actual.start_m, want.start_m, abs_tol=1e-9) and math.isclose(
        actual.end_m, want.end_m, abs_tol=1e-9
    )


PLATFORM = PlatformAxis(
    float(DOCUMENT["platform"]["length_m"]),
    tuple(
        Sector(sector["label"], _interval(sector["span"]))
        for sector in DOCUMENT["platform"]["sectors"]
    ),
)
PLACEMENT = predict(
    tuple(
        Hypothesis(
            hypothesis["label"],
            FORMATIONS[hypothesis["formation"]],
            StoppingPosition(_interval(hypothesis["front"]), Direction(hypothesis["direction"])),
        )
        for hypothesis in DOCUMENT["hypotheses"]
    ),
    PLATFORM,
)
CARS = DOCUMENT["expected"]["cars"]
COACHES = DOCUMENT["expected"]["coaches"]


def test_the_fixture_is_synthetic() -> None:
    assert DOCUMENT["nature"] == "synthetic"


def test_the_fixture_checks_every_car_and_coach() -> None:
    placed = {
        (result.label, car.coach_number) for result in PLACEMENT.hypotheses for car in result.cars
    }
    assert placed == {(expected["hypothesis"], expected["coach"]) for expected in CARS}
    assert [coach.coach_number for coach in PLACEMENT.coaches] == [e["coach"] for e in COACHES]


@pytest.mark.parametrize(
    "expected", CARS, ids=[f"{e['hypothesis']}-coach-{e['coach']}" for e in CARS]
)
def test_cars_and_doors_match_the_worked_example(expected: Any) -> None:  # noqa: ANN401 # JSON.
    result = next(h for h in PLACEMENT.hypotheses if h.label == expected["hypothesis"])
    car = next(c for c in result.cars if c.coach_number == expected["coach"])

    assert _matches(car.possible, expected["possible"])
    assert _matches(car.certain, expected["certain"])
    assert car.reach is Reach(expected["reach"])
    assert list(car.sectors) == expected["sectors"]
    assert len(car.doors) == len(expected["doors"])
    for door, want in zip(car.doors, expected["doors"], strict=True):
        assert _matches(door.centre, want["centre"])
        assert door.reach is Reach(want["reach"])
        assert list(door.sectors) == want["sectors"]


@pytest.mark.parametrize("expected", COACHES, ids=[f"coach-{e['coach']}" for e in COACHES])
def test_coaches_over_both_hypotheses_match_the_worked_example(expected: Any) -> None:  # noqa: ANN401 # JSON.
    coach = PLACEMENT.coach(expected["coach"])

    assert len(coach.possible) == len(expected["possible"])
    assert all(
        _matches(actual, want)
        for actual, want in zip(coach.possible, expected["possible"], strict=True)
    )
    assert _matches(coach.certain, expected["certain"])
    assert list(coach.hypotheses) == expected["hypotheses"]

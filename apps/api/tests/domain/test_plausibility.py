import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.errors import DomainError
from railspot_api.domain.plausibility import ALLOWANCE_M, FACTOR, WalkCheck

METRES = st.floats(min_value=0.0, max_value=10_000.0)


def test_a_walk_is_plausible_up_to_three_times_the_distance_plus_400_m() -> None:
    assert (FACTOR, ALLOWANCE_M) == (3.0, 400.0)
    assert WalkCheck(1000.0, 200.0).limit_m == 1000.0
    assert WalkCheck(1000.0, 200.0).plausible
    assert not WalkCheck(1000.5, 200.0).plausible
    # Napoli Centrale, tracks 13 to 25 (Sprint 14): 3578 m between platforms 177 m apart.
    assert not WalkCheck(3578.0, 177.0).plausible
    # Platforms that share a node are zero apart: walks within the allowance stay plausible.
    assert WalkCheck(ALLOWANCE_M, 0.0).plausible


@pytest.mark.parametrize(
    ("length", "distance", "name"),
    [
        (-1.0, 0.0, "walk length"),
        (math.nan, 0.0, "walk length"),
        (0.0, math.inf, "distance"),
        (0.0, -0.5, "distance"),
    ],
)
def test_impossible_checks_are_rejected(length: float, distance: float, name: str) -> None:
    with pytest.raises(DomainError, match=f"the {name} must be a finite, non-negative number"):
        WalkCheck(length, distance)


@given(METRES, METRES, METRES)
def test_shorter_walks_and_farther_platforms_stay_plausible(
    length: float, other: float, distance: float
) -> None:
    check = WalkCheck(length, distance)

    assert check.plausible == (length <= FACTOR * distance + ALLOWANCE_M)
    if check.plausible:
        assert WalkCheck(min(other, length), distance).plausible
        assert WalkCheck(length, distance + other).plausible

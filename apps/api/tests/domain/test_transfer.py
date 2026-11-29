import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.errors import DomainError
from railspot_api.domain.intervals import Interval
from railspot_api.domain.navigation import Arc, Movement, NavigationGraph
from railspot_api.domain.transfer import (
    ConnectionState,
    SpeedRange,
    TimeRange,
    margin,
    state,
    walking_time,
)

SPEEDS = SpeedRange(slow_m_s=1.0, fast_m_s=1.25)


def test_the_worked_example() -> None:
    walk = walking_time(Interval(50.0, 300.0), SPEEDS)

    assert walk == TimeRange(40.0, 300.0)
    assert margin(600.0, walk) == TimeRange(300.0, 560.0)
    assert state(margin(600.0, walk)) is ConnectionState.FITS
    assert state(margin(120.0, walk)) is ConnectionState.DEPENDS
    assert state(margin(30.0, walk)) is ConnectionState.TOO_SHORT
    assert state(TimeRange(0.0, 10.0)) is ConnectionState.FITS, "a zero margin still fits"


@pytest.mark.parametrize(
    ("slow", "fast", "message"),
    [
        (0.0, 1.0, "0 < slow"),
        (1.5, 1.2, "0 < slow"),
        (1.0, 4.0, "0 < slow"),
        (math.nan, 1.0, "finite"),
    ],
    ids=["zero", "inverted", "running", "nan"],
)
def test_impossible_speeds_are_rejected(slow: float, fast: float, message: str) -> None:
    with pytest.raises(DomainError, match=message):
        SpeedRange(slow, fast)


def test_impossible_ranges_and_inputs_are_rejected() -> None:
    with pytest.raises(DomainError, match="finite bounds"):
        TimeRange(0.0, math.inf)
    with pytest.raises(DomainError, match="exceeds its upper bound"):
        TimeRange(2.0, 1.0)
    with pytest.raises(DomainError, match="cannot be negative"):
        walking_time(Interval(-1.0, 5.0), SPEEDS)
    with pytest.raises(DomainError, match="window must be finite"):
        margin(math.nan, TimeRange(0.0, 1.0))


distances = st.floats(0.0, 2_000.0)
windows = st.floats(-3_600.0, 7_200.0)
speeds = st.tuples(st.floats(0.2, 3.0), st.floats(0.2, 3.0)).map(
    lambda pair: SpeedRange(*sorted(pair))
)


@given(distances, distances, speeds, windows, st.floats(0.0, 600.0))
def test_margins_grow_with_the_window_and_shrink_with_the_walk(
    a: float, b: float, assumed: SpeedRange, window: float, extra: float
) -> None:
    distance = Interval(min(a, b), max(a, b))
    walk = walking_time(distance, assumed)
    longer = Interval(distance.start_m, distance.end_m + extra)

    assert walk.lower_s <= walk.upper_s
    assert margin(window + extra, walk).lower_s >= margin(window, walk).lower_s
    assert margin(window, walking_time(longer, assumed)).lower_s <= margin(window, walk).lower_s
    assert math.isclose(
        margin(window, walk).upper_s - margin(window, walk).lower_s,
        walk.upper_s - walk.lower_s,
        abs_tol=1e-6,
    )


@given(distances, speeds, st.floats(0.0, 1.0))
def test_every_speed_in_the_range_lies_within_the_walking_time(
    distance: float, assumed: SpeedRange, fraction: float
) -> None:
    speed = assumed.slow_m_s + fraction * (assumed.fast_m_s - assumed.slow_m_s)
    walk = walking_time(Interval(distance, distance), assumed)

    assert walk.lower_s - 1e-9 <= distance / speed <= walk.upper_s + 1e-9


def test_graph_distances_reach_every_node_once() -> None:
    graph = NavigationGraph(
        (
            Arc(1, 2, 10.0, Movement.WALK, None),
            Arc(2, 3, 5.0, Movement.STAIRS, None),
            Arc(1, 3, 20.0, Movement.WALK, None),
        ),
        lifts=frozenset({2}),
        unusable_lifts=frozenset({2}),
    )

    assert graph.distances({1}) == {1: 0.0, 2: 10.0, 3: 15.0}
    assert graph.distances({1}, step_free=True) == {1: 0.0, 2: 10.0, 3: 20.0}

import itertools
import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.errors import DomainError
from railspot_api.domain.intervals import Interval, hull, union
from railspot_api.domain.platform import PlatformAxis, Reach, Sector

PLATFORM = PlatformAxis(
    100.0,
    (
        Sector("A", Interval(0.0, 40.0)),
        Sector("B", Interval(40.0, 70.0)),
        Sector("C", Interval(80.0, 100.0)),
    ),
)


@pytest.mark.parametrize(
    ("start", "end", "message"),
    [
        (math.nan, 1.0, "must be finite"),
        (0.0, math.inf, "must be finite"),
        (2.0, 1.0, "exceeds its end"),
    ],
    ids=["nan", "infinite", "inverted"],
)
def test_impossible_intervals_are_rejected(start: float, end: float, message: str) -> None:
    with pytest.raises(DomainError, match=message):
        Interval(start, end)


def test_interval_operations() -> None:
    interval = Interval(10.0, 20.0)

    assert interval.width_m == 10.0
    assert Interval.point(5.0) == Interval(5.0, 5.0)
    assert interval.shifted(-12.5) == Interval(-2.5, 7.5)
    assert interval.contains(Interval(10.0, 15.0))
    assert not interval.contains(Interval(9.0, 15.0))
    assert interval.overlaps(Interval(19.0, 30.0))
    assert not interval.overlaps(Interval(20.0, 30.0)), "touching is not overlapping"
    assert interval.intersection(Interval(20.0, 30.0)) == Interval(20.0, 20.0)
    assert interval.intersection(Interval(21.0, 30.0)) is None
    assert hull([Interval(3.0, 4.0), interval, Interval(-1.0, 0.0)]) == Interval(-1.0, 20.0)


def test_the_hull_of_nothing_is_undefined() -> None:
    with pytest.raises(DomainError, match="hull of no interval"):
        hull([])


def test_union_merges_overlapping_and_touching_intervals() -> None:
    merged = union(
        [Interval(30.0, 40.0), Interval(0.0, 10.0), Interval(5.0, 12.0), Interval(12.0, 15.0)]
    )

    assert merged == (Interval(0.0, 15.0), Interval(30.0, 40.0))
    assert union([]) == ()


finite = st.floats(-1_000.0, 1_000.0)


@st.composite
def intervals(draw: st.DrawFn) -> Interval:
    start = draw(finite)
    return Interval(start, start + draw(st.floats(0.0, 100.0)))


@given(st.lists(intervals(), max_size=8), finite)
def test_union_holds_exactly_the_positions_of_its_parts(
    parts: list[Interval], probe: float
) -> None:
    merged = union(parts)

    for before, after in itertools.pairwise(merged):
        assert before.end_m < after.start_m, "results are ordered and do not touch"
    inside_parts = any(part.start_m <= probe <= part.end_m for part in parts)
    inside_union = any(part.start_m <= probe <= part.end_m for part in merged)
    assert inside_parts == inside_union


@pytest.mark.parametrize(
    ("length", "sectors", "message"),
    [
        (0.0, (), "platform length"),
        (math.nan, (), "platform length"),
        (2_500.0, (), "platform length"),
        (50.0, (Sector("A", Interval(40.0, 60.0)),), "extends beyond the platform"),
        (
            50.0,
            (Sector("A", Interval(0.0, 30.0)), Sector("B", Interval(20.0, 50.0))),
            "overlap",
        ),
        (
            50.0,
            (Sector("B", Interval(25.0, 50.0)), Sector("A", Interval(0.0, 25.0))),
            "not listed from the start",
        ),
        (
            50.0,
            (Sector("A", Interval(0.0, 25.0)), Sector("A", Interval(25.0, 50.0))),
            "appears twice",
        ),
    ],
    ids=["zero", "nan", "too-long", "sector-beyond", "overlap", "unordered", "duplicate-label"],
)
def test_impossible_platforms_are_rejected(
    length: float, sectors: tuple[Sector, ...], message: str
) -> None:
    with pytest.raises(DomainError, match=message):
        PlatformAxis(length, sectors)


def test_a_sector_needs_a_label() -> None:
    with pytest.raises(DomainError, match="sector label"):
        Sector(" ", Interval(0.0, 1.0))


@pytest.mark.parametrize(
    ("stretch", "reach"),
    [
        (Interval(0.0, 100.0), Reach.WITHIN),
        (Interval.point(100.0), Reach.WITHIN),
        (Interval(90.0, 110.0), Reach.PARTLY),
        (Interval(-5.0, 1.0), Reach.PARTLY),
        (Interval(100.0, 120.0), Reach.BEYOND),
        (Interval.point(-0.5), Reach.BEYOND),
    ],
    ids=[
        "whole",
        "end-position",
        "past-the-end",
        "before-the-start",
        "touching-the-end",
        "point-before",
    ],
)
def test_reach_tells_whether_a_stretch_is_on_the_platform(stretch: Interval, reach: Reach) -> None:
    assert PLATFORM.reach(stretch) is reach


@pytest.mark.parametrize(
    ("stretch", "labels"),
    [
        (Interval(30.0, 85.0), ("A", "B", "C")),
        (Interval(40.0, 70.0), ("B",)),
        (Interval(72.0, 78.0), ()),
        (Interval.point(40.0), ("A", "B")),
        (Interval.point(75.0), ()),
        (Interval(-10.0, 0.0), ()),
    ],
    ids=["across", "exactly-one", "gap", "boundary-point", "point-in-gap", "touching-the-start"],
)
def test_sectors_a_stretch_falls_in(stretch: Interval, labels: tuple[str, ...]) -> None:
    assert PLATFORM.sectors_at(stretch) == labels

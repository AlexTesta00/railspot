import itertools
from datetime import UTC, datetime
lazy from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from map_gaps_testing import gappy_layout
from railspot_api.domain.map_gaps import map_gaps
from railspot_api.domain.navigation import Arc, Movement, NavigationGraph
from railspot_api.domain.provenance import Provenance, Status
from railspot_api.domain.station_layout import StationLayout
from railspot_api.infrastructure.osm import read_osm
from station_testing import ORIGIN, PLANE, write_station


def test_the_gaps_of_a_map_are_listed_for_shortest_and_step_free_walks() -> None:
    gaps = map_gaps(gappy_layout())

    assert gaps.station == "alfa"
    assert gaps.tracks == ("1", "2", "3", "4", "10")
    assert gaps.pairs == 10
    assert gaps.unreachable == ("9",)
    assert gaps.shortest.groups == (("1", "2", "3", "4"), ("10",))
    assert gaps.shortest.missing == (("1", "10"), ("2", "10"), ("3", "10"), ("4", "10"))
    implausible = [
        (walk.origin, walk.destination, round(walk.check.length_m), round(walk.check.limit_m))
        for walk in gaps.shortest.implausible
    ]
    assert implausible == [("3", "4", 1000, 430), ("2", "4", 1010, 460), ("1", "4", 1020, 490)]
    assert gaps.step_free.groups == (("1", "2"), ("3", "4"), ("10",))
    assert len(gaps.step_free.missing) == 8
    assert [(w.origin, w.destination) for w in gaps.step_free.implausible] == [("3", "4")]
    assert gaps.shortest.involving("4") == (1, 3)
    assert gaps.step_free.involving("4") == (3, 1)
    assert gaps.shortest.involving("2") == (1, 1)


def test_a_map_that_joins_every_platform_has_no_gap(tmp_path: Path) -> None:
    layout = read_osm(
        write_station(tmp_path), "riccione", ORIGIN, datetime(2026, 11, 29, tzinfo=UTC)
    )

    gaps = map_gaps(layout)

    assert gaps.unreachable == ()
    for walks in (gaps.shortest, gaps.step_free):
        assert walks.groups == (("1", "2", "3"),)
        assert walks.missing == ()
        assert walks.implausible == ()


def test_an_implausible_pair_is_told_in_its_longer_direction() -> None:
    # A one-way escalator makes the walk from B to A short and the walk back 1200 m long.
    arcs = (
        Arc(2, 1, 10.0, Movement.ESCALATOR, None),
        Arc(1, 3, 600.0, Movement.WALK, None),
        Arc(3, 2, 600.0, Movement.WALK, None),
    )
    layout = StationLayout(
        station="beta",
        edges=(),
        graph=NavigationGraph(arcs),
        positions={1: PLANE.unproject(0, 0), 2: PLANE.unproject(10, 0), 3: PLANE.unproject(5, 600)},
        platform_nodes={"A": frozenset({1}), "B": frozenset({2})},
        provenance=Provenance(
            source="openstreetmap",
            retrieved_at=datetime(2026, 11, 29, tzinfo=UTC),
            status=Status.OBSERVED,
        ),
    )

    [walk] = map_gaps(layout).shortest.implausible

    assert (walk.origin, walk.destination, walk.check.length_m) == ("A", "B", 1200.0)
    assert walk.check.distance_m == pytest.approx(10.0, abs=1e-6)


POINTS = st.lists(
    st.tuples(st.integers(-300, 300), st.integers(-300, 300)), min_size=2, max_size=8, unique=True
)


@given(POINTS, st.data())
def test_platforms_of_different_groups_have_a_walk_missing(
    points: list[tuple[int, int]], data: st.DataObject
) -> None:
    nodes = range(1, len(points) + 1)
    joined = data.draw(
        st.lists(st.tuples(st.sampled_from(nodes), st.sampled_from(nodes)), max_size=12)
    )
    movements = st.sampled_from([Movement.WALK, Movement.STAIRS])
    arcs = tuple(
        Arc(a, b, 10.0 * (1 + abs(a - b)), data.draw(movements), None) for a, b in joined if a != b
    )
    tracks = data.draw(st.lists(st.sampled_from(nodes), min_size=1, max_size=5, unique=True))
    layout = StationLayout(
        station="gamma",
        edges=(),
        graph=NavigationGraph(arcs),
        positions={
            node: PLANE.unproject(*point) for node, point in zip(nodes, points, strict=True)
        },
        platform_nodes={str(node): frozenset({node}) for node in tracks},
        provenance=Provenance(
            source="openstreetmap",
            retrieved_at=datetime(2026, 11, 29, tzinfo=UTC),
            status=Status.OBSERVED,
        ),
    )

    for walks in (map_gaps(layout).shortest, map_gaps(layout).step_free):
        assert sorted(track for group in walks.groups for track in group) == sorted(layout.tracks)
        for first, second in itertools.combinations(walks.groups, 2):
            for a, b in itertools.product(first, second):
                assert (a, b) in walks.missing or (b, a) in walks.missing
        missing = set(walks.missing)
        assert not {(w.origin, w.destination) for w in walks.implausible} & missing
        assert all(not walk.check.plausible for walk in walks.implausible)

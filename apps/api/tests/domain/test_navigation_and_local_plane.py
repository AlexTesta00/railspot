import itertools
import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.errors import DomainError
from railspot_api.domain.geo import GeoPoint, LocalPlane
from railspot_api.domain.navigation import Arc, Movement, NavigationGraph, Path

TOLERANCE = 1e-9


def _both_ways(
    source: int, target: int, length: float, movement: Movement = Movement.WALK
) -> list[Arc]:
    return [
        Arc(source, target, length, movement, None),
        Arc(target, source, length, movement, None),
    ]


# 1 -- 2 -- 3 on the platform level; 3 -> 4 by stairs or by a lift at 5; 4 on the underpass.
STATION = NavigationGraph(
    (
        *_both_ways(1, 2, 50.0),
        *_both_ways(2, 3, 20.0),
        *_both_ways(3, 4, 12.0, Movement.STAIRS),
        *_both_ways(2, 5, 30.0),
        *_both_ways(5, 4, 35.0),
        Arc(6, 4, 10.0, Movement.ESCALATOR, None),
    ),
    lifts=frozenset({5}),
)


def test_the_shortest_path_takes_the_stairs_and_the_step_free_one_the_lift() -> None:
    shortest = STATION.shortest_path({1}, {4})
    step_free = STATION.shortest_path({1}, {4}, step_free=True)

    assert shortest is not None
    assert shortest.nodes == (1, 2, 3, 4)
    assert shortest.length_m == 82.0
    assert shortest.count(Movement.STAIRS) == 1
    assert step_free is not None
    assert step_free.nodes == (1, 2, 5, 4)
    assert step_free.length_m == 115.0
    assert step_free.count(Movement.STAIRS) == 0


def test_escalators_are_one_way_and_never_step_free() -> None:
    assert STATION.shortest_path({6}, {4}) is not None
    assert STATION.shortest_path({4}, {6}) is None
    assert STATION.shortest_path({6}, {4}, step_free=True) is None


def test_unusable_lifts_and_arcs_are_avoided_by_step_free_paths() -> None:
    blocked = NavigationGraph(STATION.arcs, lifts=frozenset({5}), unusable_lifts=frozenset({5}))
    assert blocked.shortest_path({1}, {4}, step_free=True) is None
    narrow = NavigationGraph((Arc(1, 2, 5.0, Movement.WALK, wheelchair=False),))
    assert narrow.shortest_path({1}, {2}) is not None
    assert narrow.shortest_path({1}, {2}, step_free=True) is None


def test_an_origin_that_is_a_destination_is_a_path_of_no_length() -> None:
    path = STATION.shortest_path({2, 1}, {2})

    assert path == Path(nodes=(2,), arcs=())
    assert path.length_m == 0.0


def test_impossible_graphs_and_queries_are_rejected() -> None:
    with pytest.raises(DomainError, match="two different nodes"):
        Arc(1, 1, 1.0, Movement.WALK, None)
    with pytest.raises(DomainError, match="non-negative"):
        Arc(1, 2, -1.0, Movement.WALK, None)
    with pytest.raises(DomainError, match="non-negative"):
        Arc(1, 2, math.nan, Movement.WALK, None)
    with pytest.raises(DomainError, match="one of the lifts"):
        NavigationGraph((), lifts=frozenset(), unusable_lifts=frozenset({1}))
    with pytest.raises(DomainError, match="at least one origin"):
        STATION.shortest_path(set(), {1})
    assert STATION.nodes == frozenset({1, 2, 3, 4, 5, 6})


@st.composite
def graphs(draw: st.DrawFn) -> NavigationGraph:
    size = draw(st.integers(2, 6))
    arcs = [
        Arc(
            source,
            target,
            draw(st.floats(0.0, 100.0)),
            draw(st.sampled_from(Movement)),
            draw(st.sampled_from([True, False, None])),
        )
        for source, target in draw(
            st.lists(st.tuples(st.integers(0, size - 1), st.integers(0, size - 1)), max_size=12)
        )
        if source != target
    ]
    lifts = draw(st.frozensets(st.integers(0, size - 1), max_size=2))
    unusable = draw(st.frozensets(st.sampled_from(sorted(lifts)))) if lifts else frozenset()
    return NavigationGraph(tuple(arcs), lifts=lifts, unusable_lifts=unusable)


def _brute_force(
    graph: NavigationGraph, origins: set[int], destinations: set[int], *, step_free: bool
) -> float | None:
    """The shortest length over every simple path, by enumeration."""
    best: float | None = None
    usable = [arc for arc in graph.arcs if arc.step_free or not step_free]

    def walk(node: int, length: float, visited: frozenset[int]) -> None:
        nonlocal best
        if node in destinations:
            best = length if best is None else min(best, length)
            return
        if step_free and node in graph.unusable_lifts:
            return
        for arc in usable:
            if arc.source == node and arc.target not in visited:
                walk(arc.target, length + arc.length_m, visited | {arc.target})

    for origin in origins:
        walk(origin, 0.0, frozenset({origin}))
    return best


@given(graph=graphs(), data=st.data(), step_free=st.booleans())
def test_dijkstra_finds_the_shortest_of_all_paths(
    graph: NavigationGraph, data: st.DataObject, *, step_free: bool
) -> None:
    nodes = sorted(graph.nodes | {0, 1})
    origins = data.draw(st.sets(st.sampled_from(nodes), min_size=1, max_size=2))
    destinations = data.draw(st.sets(st.sampled_from(nodes), min_size=1, max_size=2))

    path = graph.shortest_path(origins, destinations, step_free=step_free)
    expected = _brute_force(graph, origins, destinations, step_free=step_free)

    if expected is None:
        assert path is None
        return
    assert path is not None
    assert math.isclose(path.length_m, expected, abs_tol=TOLERANCE)
    assert path.nodes[0] in origins
    assert path.nodes[-1] in destinations
    for arc, (start, end) in zip(path.arcs, itertools.pairwise(path.nodes), strict=True):
        assert (arc.source, arc.target) == (start, end)
    if step_free:
        assert all(arc.step_free for arc in path.arcs)
        assert not set(path.nodes[:-1]) & graph.unusable_lifts


@given(graphs(), st.integers(0, 5), st.integers(0, 5))
def test_a_step_free_path_is_never_shorter(graph: NavigationGraph, origin: int, end: int) -> None:
    step_free = graph.shortest_path({origin}, {end}, step_free=True)
    any_path = graph.shortest_path({origin}, {end})

    if step_free is not None:
        assert any_path is not None
        assert any_path.length_m <= step_free.length_m + TOLERANCE


@given(graphs(), st.integers(0, 5), st.integers(0, 5))
def test_two_way_walkways_give_the_same_length_both_ways(
    graph: NavigationGraph, origin: int, end: int
) -> None:
    both = NavigationGraph(
        tuple(arc for one in graph.arcs for arc in _both_ways(one.source, one.target, one.length_m))
    )
    there, back = both.shortest_path({origin}, {end}), both.shortest_path({end}, {origin})

    assert (there is None) == (back is None)
    if there is not None and back is not None:
        assert math.isclose(there.length_m, back.length_m, abs_tol=TOLERANCE)


ROME = GeoPoint(41.9005815, 12.5025272)


def test_the_local_plane_uses_the_radii_of_curvature_at_its_origin() -> None:
    plane = LocalPlane(ROME)
    north = GeoPoint(ROME.lat + 0.001, ROME.lon)
    east = GeoPoint(ROME.lat, ROME.lon + 0.001)

    assert plane.project(ROME) == (0.0, 0.0)
    # Geodesic distances on the WGS 84 spheroid computed by PostGIS 3.7 (ST_Distance on
    # geography) on 2026-11-29: 111.0714 m, 82.9796 m and 138.6447 m.
    assert math.isclose(plane.distance_m(ROME, north), 111.0714, abs_tol=1e-3)
    assert math.isclose(plane.distance_m(ROME, east), 82.9796, abs_tol=1e-3)
    assert math.isclose(plane.length_m((ROME, north, east)), 111.0714 + 138.6447, abs_tol=1e-3)
    assert plane.length_m((ROME,)) == 0.0


nearby = st.builds(
    GeoPoint,
    st.floats(ROME.lat - 0.01, ROME.lat + 0.01),
    st.floats(ROME.lon - 0.01, ROME.lon + 0.01),
)


@given(nearby, nearby, nearby)
def test_local_distances_are_a_metric(first: GeoPoint, second: GeoPoint, third: GeoPoint) -> None:
    plane = LocalPlane(ROME)

    assert math.isclose(plane.distance_m(first, second), plane.distance_m(second, first))
    assert plane.distance_m(first, first) == 0.0
    assert plane.distance_m(first, third) <= (
        plane.distance_m(first, second) + plane.distance_m(second, third) + TOLERANCE
    )

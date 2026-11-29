import math
from datetime import UTC, datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.errors import DomainError
from railspot_api.domain.geo import GeoPoint, LocalPlane
from railspot_api.domain.navigation import Arc, Movement, NavigationGraph
from railspot_api.domain.provenance import Provenance, Status, Unknown
from railspot_api.domain.rolling_stock import Side
from railspot_api.domain.station_layout import (
    EdgeOrigin,
    PlatformEdge,
    StationLayout,
    area_axis,
    bearing_deg,
    middle_of,
    oriented,
    side_of,
)

ORIGIN = GeoPoint(45.0, 10.0)
PLANE = LocalPlane(ORIGIN)
OSM = Provenance(
    source="openstreetmap", retrieved_at=datetime(2026, 11, 29, tzinfo=UTC), status=Status.INFERRED
)


def _at(x: float, y: float) -> GeoPoint:
    return PLANE.unproject(x, y)


def _edge(**overrides: object) -> PlatformEdge:
    values: dict[str, object] = {
        "track": "1",
        "origin": EdgeOrigin.PLATFORM_LINE,
        "axis": (_at(0, 0), _at(100, 0)),
        "length_m": 100.0,
        "platform_side": Unknown("Not mapped."),
        "provenance": OSM,
    }
    values.update(overrides)
    return PlatformEdge(**values)  # type: ignore[arg-type] # Test overrides of any field.


def test_the_local_plane_inverts_its_projection() -> None:
    point = _at(123.4, -56.7)

    assert all(
        math.isclose(a, b, abs_tol=1e-9)
        for a, b in zip(PLANE.project(point), (123.4, -56.7), strict=True)
    )
    distance, nearest = PLANE.nearest_on((_at(0, 0), _at(100, 0)), _at(40, 30))
    assert math.isclose(distance, 30.0, abs_tol=1e-6)
    assert math.isclose(PLANE.distance_m(nearest, _at(40, 0)), 0.0, abs_tol=1e-6)
    with pytest.raises(DomainError, match="two points"):
        PLANE.nearest_on((_at(0, 0),), _at(1, 1))


def test_axes_start_at_the_end_from_which_they_head_east() -> None:
    westward = (_at(100, 10), _at(0, 0))
    northward = (_at(0, 0), _at(0, 100))
    southward = (_at(0, 100), _at(0, 0))

    assert oriented(PLANE, westward) == westward[::-1]
    assert oriented(PLANE, northward) == northward
    assert oriented(PLANE, southward) == northward, "a due-south line is turned to head north"
    with pytest.raises(DomainError, match="two distinct ends"):
        oriented(PLANE, (_at(5, 5), _at(5, 5)))
    with pytest.raises(DomainError, match="two distinct ends"):
        oriented(PLANE, (_at(5, 5),))


angles = st.floats(0.0, 359.999)
lengths = st.floats(1.0, 500.0)


@given(angles, lengths)
def test_the_axis_does_not_depend_on_how_the_line_was_drawn(angle: float, length: float) -> None:
    rad = math.radians(angle)
    line = (_at(0, 0), _at(length * math.sin(rad), length * math.cos(rad)))

    forward, backward = oriented(PLANE, line), oriented(PLANE, line[::-1])

    assert forward == backward
    assert 0.0 <= bearing_deg(PLANE, forward[0], forward[-1]) < 180.0


def test_an_area_axis_joins_its_farthest_vertices() -> None:
    rectangle = (_at(0, 0), _at(300, 0), _at(300, 10), _at(0, 10))

    start, end = area_axis(PLANE, rectangle)

    assert math.isclose(PLANE.distance_m(start, end), math.hypot(300, 10), abs_tol=1e-6)
    assert start.lon < end.lon
    with pytest.raises(DomainError, match="at least two vertices"):
        area_axis(PLANE, (_at(0, 0),))


def test_the_middle_and_the_side_follow_curved_axes() -> None:
    curve = (_at(0, 0), _at(100, 20), _at(200, 0))

    middle = middle_of(PLANE, curve)

    assert math.isclose(PLANE.distance_m(middle, _at(100, 20)), 0.0, abs_tol=1e-6)
    assert side_of(PLANE, curve, _at(100, 25)) is Side.LEFT
    assert side_of(PLANE, curve, _at(100, 15)) is Side.RIGHT, "below the curve, above its chord"
    assert side_of(PLANE, (_at(0, 0), _at(0, 0), _at(10, 0)), _at(5, -1)) is Side.RIGHT
    with pytest.raises(DomainError, match="lies on the axis"):
        side_of(PLANE, curve, _at(50, 10))
    with pytest.raises(DomainError, match="without length"):
        middle_of(PLANE, (_at(1, 1), _at(1, 1)))


def test_the_middle_may_lie_beyond_the_first_segment() -> None:
    middle = middle_of(PLANE, (_at(0, 0), _at(10, 0), _at(30, 0)))

    assert PLANE.distance_m(middle, _at(15, 0)) < 1e-6


def test_the_middle_of_a_line_ending_in_a_repeated_point() -> None:
    assert PLANE.distance_m(middle_of(PLANE, (_at(0, 0), _at(10, 0), _at(10, 0))), _at(5, 0)) < 1e-6


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"track": " "}, "track number"),
        ({"axis": (_at(0, 0),)}, "needs two points"),
        ({"length_m": 0.0}, "must be in"),
        ({"length_m": math.inf}, "must be in"),
    ],
    ids=["blank-track", "one-point", "no-length", "infinite"],
)
def test_impossible_platform_edges_are_rejected(overrides: dict[str, object], message: str) -> None:
    with pytest.raises(DomainError, match=message):
        _edge(**overrides)


GRAPH = NavigationGraph(
    (Arc(1, 2, 10.0, Movement.WALK, None), Arc(2, 1, 10.0, Movement.WALK, None))
)
POSITIONS = {1: _at(0, 0), 2: _at(10, 0), 3: _at(20, 0)}


def test_a_layout_finds_paths_between_tracks_in_natural_order() -> None:
    layout = StationLayout(
        station="synthetic",
        edges=(_edge(),),
        graph=GRAPH,
        positions=POSITIONS,
        platform_nodes={
            "10": frozenset({1}),
            "2": frozenset({2}),
            "1 Est": frozenset({3}),
            "B": frozenset({3}),
        },
        provenance=OSM,
    )

    assert layout.tracks == ("1 Est", "2", "10", "B")
    path = layout.path("10", "2")
    assert path is not None
    assert path.length_m == 10.0
    assert layout.path("10", "B") is None
    with pytest.raises(DomainError, match="track '7' has no platform"):
        layout.path("7", "2")


def test_a_layout_places_every_node() -> None:
    with pytest.raises(DomainError, match="nodes without a position"):
        StationLayout(
            station="synthetic",
            edges=(),
            graph=GRAPH,
            positions={1: _at(0, 0)},
            platform_nodes={},
            provenance=OSM,
        )

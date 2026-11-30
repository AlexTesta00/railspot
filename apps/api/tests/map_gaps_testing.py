"""A synthetic station whose map has gaps, shared by the tests of the gaps and of their report.

Positions are in metres east (``x``) and north (``y``) of :data:`ORIGIN`; the station is invented
and describes no real place.

- The platforms of tracks 1, 2, 3 and 4 lie 10 m apart, from south to north; the platform of track
  10, 100 m north, has no walkway; track 9 has a mapped platform that no walkway reaches.
- A walkway joins 1 and 2 (10 m) and stairs join 2 and 3 (10 m); 3 reaches 4 only through a node
  500 m east, 500 m each way: 1000 m against a limit of 3 x 10 + 400 = 430 m.

Shortest walks: one group of tracks 1 to 4, and track 10 alone; implausible pairs 3-4 (1000 m,
570 m beyond the limit), 2-4 (1010 m, 550 m beyond) and 1-4 (1020 m, 530 m beyond). Step-free
walks: groups 1-2 and 3-4, and track 10 alone; implausible pair 3-4.
"""

from datetime import UTC, datetime

from railspot_api.domain.geo import GeoPoint, LocalPlane
from railspot_api.domain.navigation import Arc, Movement, NavigationGraph
from railspot_api.domain.provenance import Provenance, Status, Unknown
from railspot_api.domain.station_layout import EdgeOrigin, PlatformEdge, StationLayout

ORIGIN = GeoPoint(43.0, 11.0)
PLANE = LocalPlane(ORIGIN)
RETRIEVED_AT = datetime(2026, 11, 29, 10, 2, tzinfo=UTC)
TRACK_NODES = {"1": 1, "2": 2, "3": 3, "4": 4, "10": 10}
_POSITIONS = {1: (0, 0), 2: (0, 10), 3: (0, 20), 4: (0, 30), 5: (500, 25), 10: (0, 100)}


def _both_ways(source: int, target: int, length: float, movement: Movement) -> tuple[Arc, Arc]:
    return (
        Arc(source, target, length, movement, None),
        Arc(target, source, length, movement, None),
    )


def _edge(track: str, y: float) -> PlatformEdge:
    return PlatformEdge(
        track=track,
        origin=EdgeOrigin.PLATFORM_LINE,
        axis=(PLANE.unproject(-50, y), PLANE.unproject(50, y)),
        length_m=100.0,
        platform_side=Unknown("Not mapped."),
        provenance=Provenance(
            source="openstreetmap",
            retrieved_at=RETRIEVED_AT,
            status=Status.INFERRED,
            evidence=f"https://www.openstreetmap.org/way/90{track}",
        ),
    )


def gappy_layout(station: str = "alfa") -> StationLayout:
    """The layout of the synthetic station with gaps."""
    arcs = (
        *_both_ways(1, 2, 10.0, Movement.WALK),
        *_both_ways(2, 3, 10.0, Movement.STAIRS),
        *_both_ways(3, 5, 500.0, Movement.WALK),
        *_both_ways(5, 4, 500.0, Movement.WALK),
    )
    return StationLayout(
        station=station,
        edges=(
            *(_edge(track, _POSITIONS[node][1]) for track, node in TRACK_NODES.items()),
            _edge("9", 200.0),
        ),
        graph=NavigationGraph(arcs),
        positions={node: PLANE.unproject(x, y) for node, (x, y) in _POSITIONS.items()},
        platform_nodes={track: frozenset({node}) for track, node in TRACK_NODES.items()},
        provenance=Provenance(
            source="openstreetmap", retrieved_at=RETRIEVED_AT, status=Status.OBSERVED
        ),
    )

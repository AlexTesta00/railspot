"""A synthetic station in the Overpass JSON format, shared by the station-layout tests.

Positions are given in metres east (``x``) and north (``y``) of :data:`ORIGIN` and placed on the
map with the plane tangent at the origin, so the expected lengths can be worked out by hand. The
station is invented: it describes no real place.

- Tracks 1 and 2 (numbered on the map) run east-west at ``y = -5`` and ``y = 15``; an unnumbered
  track runs at ``y = 45``.
- An island platform area, ``ref=1;2``, spans ``x`` from -150 to 150 and ``y`` from -2 to 12.
- Track 3 has a mapped platform edge from ``(-100, 38)`` to ``(100, 38)``, beside a platform line
  ``ref=3`` from ``(-100, 40)`` to ``(150, 40)``, which the edge supersedes.
- An underpass (``tunnel=yes``) runs from ``U1 (0, -10)`` to ``U3 (0, 30)``. Stairs go down from
  the island at ``(0, -2)`` to U1 and up from U3 to the line at ``(0, 40)``; lifts stand at
  ``(5, -2)`` and ``(5, 40)`` with step-free walkways to U1 and U3; a one-way escalator climbs from
  U3 to ``(-5, 40)``.
- Excluded on purpose: a walkway across track 2 at grade, from ``(150, 12)`` to ``(150, 40)``
  (its node at ``(150, 15)`` belongs to the track), which would cut the walk to 28 m; a private
  walkway; a tram platform; and a platform 300 m from any track.

Shortest walk from track 1 to track 3: 8 + 40 + 10 = 58 m with two stairs; step-free:
sqrt(89) + 40 + sqrt(125) = 60.61 m through both lifts.
"""

import json
import math
from typing import Any
lazy from pathlib import Path

from railspot_api.domain.geo import GeoPoint, LocalPlane

ORIGIN = GeoPoint(44.0, 12.0)
PLANE = LocalPlane(ORIGIN)
OSM_BASE = "2026-11-29T09:00:00Z"
SHORTEST_1_TO_3_M = 58.0
STEP_FREE_1_TO_3_M = math.sqrt(89) + 40 + math.sqrt(125)
ISLAND_AXIS_M = math.hypot(300, 14)

_NODES = {
    # Tracks.
    101: (-200, -5),
    102: (200, -5),
    111: (-200, 15),
    112: (150, 15),
    113: (200, 15),
    121: (-200, 45),
    122: (200, 45),
    # Island platform outline, with the stair node and the lift.
    201: (-150, -2),
    202: (0, -2),
    203: (5, -2),
    204: (150, -2),
    205: (150, 12),
    206: (-150, 12),
    # Platform edge and line of track 3.
    301: (-100, 38),
    302: (100, 38),
    311: (-100, 40),
    312: (-5, 40),
    313: (0, 40),
    314: (5, 40),
    315: (150, 40),
    # Underpass.
    401: (0, -10),
    402: (0, 30),
    # Staff room, tram stop, distant platform.
    501: (30, -10),
    601: (0, 200),
    602: (40, 200),
    701: (0, 300),
    702: (60, 300),
}


def _node(identifier: int, tags: dict[str, str] | None = None) -> dict[str, Any]:
    point = PLANE.unproject(*_NODES[identifier])
    node: dict[str, Any] = {"type": "node", "id": identifier, "lat": point.lat, "lon": point.lon}
    if tags:
        node["tags"] = tags
    return node


def _way(identifier: int, nodes: list[int], **tags: str) -> dict[str, Any]:
    return {"type": "way", "id": identifier, "nodes": nodes, "tags": tags}


def synthetic_station() -> dict[str, Any]:
    """The Overpass document of the synthetic station."""
    tagged = {
        112: {"railway": "crossing"},
        203: {"highway": "elevator"},
        314: {"highway": "elevator", "wheelchair": "yes"},
    }
    return {
        "version": 0.6,
        "osm3s": {"timestamp_osm_base": OSM_BASE, "copyright": "Synthetic test data."},
        "elements": [
            *(_node(identifier, tagged.get(identifier)) for identifier in _NODES),
            _way(1001, [101, 102], railway="rail", **{"railway:track_ref": "1"}),
            _way(1002, [111, 112, 113], railway="rail", **{"railway:track_ref": "2"}),
            _way(1003, [121, 122], railway="rail"),
            _way(2001, [201, 202, 203, 204, 205, 206, 201], railway="platform", ref="1;2"),
            _way(3001, [301, 302], railway="platform_edge", ref="3"),
            _way(3002, [311, 312, 313, 314, 315], railway="platform", ref="3"),
            _way(4001, [401, 402], highway="footway", tunnel="yes", level="-1"),
            _way(4002, [202, 401], highway="steps", incline="down"),
            _way(4003, [402, 313], highway="steps", incline="up"),
            _way(4004, [203, 401], highway="footway"),
            _way(4005, [402, 314], highway="footway"),
            _way(4006, [402, 312], highway="footway", conveying="forward", incline="up"),
            _way(4007, [205, 112, 315], highway="footway"),
            _way(4008, [401, 501], highway="footway", access="private"),
            _way(6001, [601, 602], railway="platform", ref="T1", tram="yes"),
            _way(7001, [701, 702], railway="platform", ref="9"),
        ],
    }


def write_station(directory: Path, document: dict[str, Any] | None = None) -> Path:
    """Write ``document`` (by default the synthetic station) and return its path."""
    path = directory / "station.json"
    path.write_text(json.dumps(document or synthetic_station()), encoding="utf-8")
    return path

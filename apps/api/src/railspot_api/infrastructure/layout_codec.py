"""JSON form of a station layout, as stored in the OpenStreetMap layer of the database.

The document is versioned. Arcs and node positions, the bulk of a layout, are arrays rather than
objects: ``[source, target, length_m, movement, wheelchair, element, incline, passage]`` and
``[node, lat, lon]``. Version 1, stored before arcs had an incline and a passage, still reads,
with neither known.
"""

from railspot_api.domain.errors import DomainError
from railspot_api.domain.geo import GeoPoint
from railspot_api.domain.navigation import Arc, Incline, Movement, NavigationGraph, Passage
from railspot_api.domain.provenance import Known, Unknown
from railspot_api.domain.rolling_stock import Side
from railspot_api.domain.station_layout import EdgeOrigin, PlatformEdge, StationLayout
from railspot_api.infrastructure.json_codec import (
    JsonShapeError,
    provenance_from_json,
    provenance_to_json,
    require_list,
    require_number,
    require_object,
    require_str,
    sourced_from_json,
)

VERSION = 2
_ARC_FIELDS = {1: 6, 2: 8}
"""Fields of an arc in each version of the document."""


def _point(value: object, location: str) -> GeoPoint:
    if not isinstance(value, list) or len(value) != 2:  # noqa: PLR2004 # Latitude and longitude.
        raise JsonShapeError(location=location, problem="expected [lat, lon]")
    try:
        return GeoPoint(float(value[0]), float(value[1]))
    except (TypeError, ValueError, DomainError) as error:
        raise JsonShapeError(location=location, problem=str(error)) from error


def _side(value: object, location: str) -> Side:
    try:
        return Side(str(value))
    except ValueError as error:
        raise JsonShapeError(location=location, problem=f"unknown side {value!r}") from error


def _int(value: object, location: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise JsonShapeError(location=location, problem="expected an integer")
    return value


def _edge(value: object, location: str) -> PlatformEdge:
    document = require_object(value, location)
    try:
        return PlatformEdge(
            track=require_str(document, "track", location),
            origin=EdgeOrigin(require_str(document, "origin", location)),
            axis=tuple(
                _point(point, f"{location}/axis/{index}")
                for index, point in enumerate(require_list(document, "axis", location))
            ),
            length_m=require_number(document, "length_m", location),
            platform_side=sourced_from_json(
                document.get("platform_side"), f"{location}/platform_side", _side
            ),
            provenance=provenance_from_json(document.get("provenance"), f"{location}/provenance"),
        )
    except JsonShapeError:
        raise
    except (DomainError, ValueError) as error:
        raise JsonShapeError(location=location, problem=str(error)) from error


def _arc(value: object, location: str, version: int) -> Arc:
    fields = _ARC_FIELDS[version]
    if not isinstance(value, list) or len(value) != fields:
        raise JsonShapeError(location=location, problem=f"expected {fields} fields")
    source, target, length, movement, wheelchair, element = value[:6]
    incline, passage = value[6:] if version > 1 else (None, None)
    if wheelchair is not None and not isinstance(wheelchair, bool):
        raise JsonShapeError(location=location, problem="wheelchair must be true, false or null")
    if element is not None and not isinstance(element, str):
        raise JsonShapeError(location=location, problem="element must be a string or null")
    try:
        return Arc(
            _int(source, location),
            _int(target, location),
            float(length),
            Movement(str(movement)),
            wheelchair,
            element=element,
            incline=None if incline is None else Incline(str(incline)),
            passage=None if passage is None else Passage(str(passage)),
        )
    except JsonShapeError:
        raise
    except (TypeError, ValueError, DomainError) as error:
        raise JsonShapeError(location=location, problem=str(error)) from error


def layout_from_json(value: object, location: str = "") -> StationLayout:
    """Parse a stored station layout."""
    document = require_object(value, location)
    version = document.get("version")
    if isinstance(version, bool) or not isinstance(version, int) or version not in _ARC_FIELDS:
        raise JsonShapeError(location=f"{location}/version", problem=f"expected 1 to {VERSION}")
    positions: dict[int, GeoPoint] = {}
    for index, item in enumerate(require_list(document, "positions", location)):
        where = f"{location}/positions/{index}"
        if not isinstance(item, list) or len(item) != 3:  # noqa: PLR2004 # Node, latitude, longitude.
            raise JsonShapeError(location=where, problem="expected [node, lat, lon]")
        positions[_int(item[0], where)] = _point(item[1:], where)
    platforms = require_object(document.get("platform_nodes"), f"{location}/platform_nodes")
    try:
        return StationLayout(
            station=require_str(document, "station", location),
            edges=tuple(
                _edge(item, f"{location}/edges/{index}")
                for index, item in enumerate(require_list(document, "edges", location))
            ),
            graph=NavigationGraph(
                tuple(
                    _arc(item, f"{location}/arcs/{index}", version)
                    for index, item in enumerate(require_list(document, "arcs", location))
                ),
                lifts=frozenset(
                    _int(n, f"{location}/lifts") for n in require_list(document, "lifts", location)
                ),
                unusable_lifts=frozenset(
                    _int(n, f"{location}/unusable_lifts")
                    for n in require_list(document, "unusable_lifts", location)
                ),
            ),
            positions=positions,
            platform_nodes={
                track: frozenset(
                    _int(n, f"{location}/platform_nodes/{track}")
                    for n in require_list(platforms, track, f"{location}/platform_nodes")
                )
                for track in platforms
            },
            provenance=provenance_from_json(document.get("provenance"), f"{location}/provenance"),
        )
    except DomainError as error:
        raise JsonShapeError(location=location, problem=str(error)) from error


def layout_to_json(layout: StationLayout) -> dict[str, object]:
    """Render a station layout for storage."""
    return {
        "version": VERSION,
        "station": layout.station,
        "provenance": provenance_to_json(layout.provenance),
        "edges": [
            {
                "track": edge.track,
                "origin": edge.origin.value,
                "axis": [[point.lat, point.lon] for point in edge.axis],
                "length_m": edge.length_m,
                "platform_side": _sourced_side(edge),
                "provenance": provenance_to_json(edge.provenance),
            }
            for edge in layout.edges
        ],
        "arcs": [
            [
                arc.source,
                arc.target,
                arc.length_m,
                arc.movement.value,
                arc.wheelchair,
                arc.element,
                None if arc.incline is None else arc.incline.value,
                None if arc.passage is None else arc.passage.value,
            ]
            for arc in layout.graph.arcs
        ],
        "lifts": sorted(layout.graph.lifts),
        "unusable_lifts": sorted(layout.graph.unusable_lifts),
        "positions": [
            [node, point.lat, point.lon] for node, point in sorted(layout.positions.items())
        ],
        "platform_nodes": {
            track: sorted(nodes) for track, nodes in sorted(layout.platform_nodes.items())
        },
    }


def _sourced_side(edge: PlatformEdge) -> dict[str, object]:
    match edge.platform_side:
        case Known(value=side, provenance=provenance):
            return {"value": side.value, "provenance": provenance_to_json(provenance)}
        case Unknown(reason=reason):
            return {"value": None, "unknown_reason": reason}

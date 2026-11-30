"""Read an Overpass API extract of a station into its layout (OpenStreetMap, ODbL 1.0).

Derivation rules (the method of the derivative database, ODbL 1.0 §4.6):

- **Platforms** are ways and multipolygon relations tagged ``railway=platform``, or
  ``public_transport=platform`` with ``train=yes``; ``ref`` lists the tracks they serve,
  separated by ``;`` or ``,``. A closed way is an area; a relation is the area of its outer ways.
- **Platform edges** are ways tagged ``railway=platform_edge`` with a ``ref``. A track served by a
  mapped edge takes its axis from the edge; otherwise from the platform's line or area.
- **Sides** come from the track: a way tagged ``railway=rail`` whose ``railway:track_ref`` is the
  track number, with a node within :data:`SIDE_SEARCH_M` of the middle of the axis.
- **Walkways** are ways tagged ``highway`` = ``footway``, ``pedestrian``, ``steps`` or
  ``corridor``, the platforms and the outer ways of platform relations, unless ``access`` or
  ``foot`` is ``no`` or ``private``. Steps are stairs; ``conveying`` makes an escalator, one-way
  when it is ``forward`` or ``backward``. Lifts are nodes tagged ``highway=elevator``.
- **Inclines and passages**: a walkway goes up or down as its ``incline`` says, ``up``, ``down`` or
  a signed slope, in the direction of the way and the other way round when travelled backwards;
  ``tunnel=yes`` makes it an underpass, a ``bridge`` other than ``no`` an overpass. Other values,
  such as ``tunnel=building_passage``, say nothing about either.
- **Tracks are never crossed on foot**: a node that belongs to a ``railway=rail`` way, or is
  tagged ``railway=crossing`` or ``railway=level_crossing``, is left out of the walkways.
"""

import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any
lazy from collections.abc import Iterable, Iterator
lazy from pathlib import Path

from railspot_api.domain.errors import DomainError
from railspot_api.domain.geo import GeoPoint, LocalPlane
from railspot_api.domain.navigation import Arc, Incline, Movement, NavigationGraph, Passage
from railspot_api.domain.provenance import Known, Provenance, Status, Unknown, Validation
from railspot_api.domain.station_layout import (
    EdgeOrigin,
    PlatformEdge,
    StationLayout,
    area_axis,
    middle_of,
    oriented,
    side_of,
)
lazy from railspot_api.domain.provenance import Sourced
lazy from railspot_api.domain.rolling_stock import Side

SOURCE = "openstreetmap"
SIDE_SEARCH_M = 20.0
"""How far from the middle of a platform axis a track's node may be to give the platform side."""
RAIL_SEARCH_M = 25.0
"""How far from a mapped railway track a platform may lie and still be a train platform."""
OTHER_MODES = ("tram", "subway", "light_rail", "monorail", "funicular", "bus")
WALKWAYS = frozenset({"footway", "pedestrian", "steps", "corridor"})
CLOSED = frozenset({"no", "private"})
CROSSINGS = frozenset({"crossing", "level_crossing"})
_REFS = re.compile(r"[;,]")
_SLOPE = re.compile(r"([+-]?\d+(?:[.,]\d+)?)\s*(?:%|°)?")
_ELEMENT_URL = "https://www.openstreetmap.org/{kind}/{id}"
MIN_AREA_NODES = 4


class OsmError(ValueError):
    """The extract cannot be read; the message names the element at fault."""


@dataclass(frozen=True, slots=True)
class _Way:
    id: int
    nodes: tuple[int, ...]
    tags: dict[str, str]

    @property
    def closed(self) -> bool:
        return len(self.nodes) >= MIN_AREA_NODES and self.nodes[0] == self.nodes[-1]


@dataclass(frozen=True, slots=True)
class _Platform:
    element: str
    tracks: tuple[str, ...]
    nodes: tuple[int, ...]
    area: bool
    walkways: tuple[_Way, ...]


def _refs(value: str | None) -> tuple[str, ...]:
    return tuple(dict.fromkeys(part.strip() for part in _REFS.split(value or "") if part.strip()))


class _Extract:
    """The elements of an Overpass document, indexed by id."""

    def __init__(self, document: Any) -> None:  # noqa: ANN401 # JSON documents have no static shape.
        if not isinstance(document, dict) or not isinstance(document.get("elements"), list):
            message = "not an Overpass JSON document: no list of elements"
            raise OsmError(message)
        self.base = _instant(document.get("osm3s", {}).get("timestamp_osm_base"))
        self.nodes: dict[int, GeoPoint] = {}
        self.node_tags: dict[int, dict[str, str]] = {}
        self.ways: dict[int, _Way] = {}
        self.relations: list[dict[str, Any]] = []
        for element in document["elements"]:
            self._add(element)

    def _add(self, element: Any) -> None:  # noqa: ANN401 # JSON documents have no static shape.
        kind, identifier = element.get("type"), element.get("id")
        tags = {str(k): str(v) for k, v in (element.get("tags") or {}).items()}
        try:
            if kind == "node":
                self.nodes[identifier] = GeoPoint(float(element["lat"]), float(element["lon"]))
                self.node_tags[identifier] = tags
            elif kind == "way":
                self.ways[identifier] = _Way(identifier, tuple(element["nodes"]), tags)
            elif kind == "relation":
                self.relations.append(element)
        except (KeyError, TypeError, ValueError, DomainError) as error:
            message = f"{kind}/{identifier}: unreadable element ({error})"
            raise OsmError(message) from error

    def points(self, way: _Way) -> tuple[GeoPoint, ...]:
        missing = [node for node in way.nodes if node not in self.nodes]
        if missing:
            message = f"way/{way.id}: nodes {missing[:3]} are missing from the extract"
            raise OsmError(message)
        return tuple(self.nodes[node] for node in way.nodes)

    def platforms(self) -> Iterator[_Platform]:
        for way in self.ways.values():
            if _is_platform(way.tags):
                yield _Platform(
                    f"way/{way.id}", _refs(way.tags.get("ref")), way.nodes, way.closed, (way,)
                )
        for relation in self.relations:
            tags = relation.get("tags") or {}
            if _is_platform(tags) and tags.get("type") == "multipolygon":
                outer = tuple(
                    self.ways[member["ref"]]
                    for member in relation.get("members", [])
                    if member.get("type") == "way"
                    and member.get("role") == "outer"
                    and member.get("ref") in self.ways
                )
                nodes = tuple(dict.fromkeys(n for way in outer for n in way.nodes))
                element = f"relation/{relation['id']}"
                if nodes:
                    yield _Platform(
                        element, _refs(tags.get("ref")), nodes, area=True, walkways=outer
                    )


def _is_platform(tags: dict[str, str]) -> bool:
    """A railway platform, not one of trams, metros or buses."""
    if tags.get("train") == "yes":
        return tags.get("railway") == "platform" or tags.get("public_transport") == "platform"
    other_modes = any(tags.get(mode) == "yes" for mode in OTHER_MODES)
    return tags.get("railway") == "platform" and not other_modes


def _beside_rail(context: _Context, platform: _Platform) -> bool:
    """Whether a mapped railway track runs within :data:`RAIL_SEARCH_M` of the platform."""
    extract = context.extract
    points = tuple(extract.nodes[n] for n in platform.nodes if n in extract.nodes)
    if not points:
        return False
    middle = points[len(points) // 2]
    return any(
        context.plane.nearest_on(extract.points(way), middle)[0] <= RAIL_SEARCH_M
        for way in extract.ways.values()
        if way.tags.get("railway") == "rail" and len(way.nodes) > 1
    )


def _instant(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError as error:
        message = f"unreadable timestamp of the extract: {value!r}"
        raise OsmError(message) from error


@dataclass(frozen=True, slots=True)
class _Context:
    extract: _Extract
    plane: LocalPlane
    retrieved_at: datetime

    def provenance(self, kind: str, identifier: int, note: str) -> Provenance:
        return Provenance(
            source=SOURCE,
            retrieved_at=self.retrieved_at,
            observed_at=self.extract.base,
            status=Status.INFERRED,
            evidence=_ELEMENT_URL.format(kind=kind, id=identifier),
            validation=Validation.UNVERIFIED,
            note=note,
        )


def _platform_side(context: _Context, axis: tuple[GeoPoint, ...], track: str) -> Sourced[Side]:
    """The side of ``track`` on which the platform lies, from the nearest way of that track."""
    middle = middle_of(context.plane, axis)
    candidates = [
        (*context.plane.nearest_on(context.extract.points(way), middle), way.id)
        for way in context.extract.ways.values()
        if way.tags.get("railway") == "rail"
        and track in _refs(way.tags.get("railway:track_ref"))
        and len(way.nodes) > 1
    ]
    near = min(candidates, key=lambda candidate: candidate[0], default=None)
    if near is None or near[0] > SIDE_SEARCH_M:
        return Unknown(
            f"The map numbers no track {track!r} within {SIDE_SEARCH_M:g} m of the platform."
        )
    _, point, way_id = near
    try:
        rail_side = side_of(context.plane, axis, point)
    except DomainError:
        return Unknown(f"The mapped track {track!r} lies on the axis of the platform: no side.")
    return Known(
        rail_side.opposite(),
        context.provenance(
            "way", way_id, f"Side computed by RailSpot from the mapped track {track!r}."
        ),
    )


def _edge(
    context: _Context, element: str, track: str, origin: EdgeOrigin, points: tuple[GeoPoint, ...]
) -> PlatformEdge:
    kind, _, identifier = element.partition("/")
    try:
        axis = (
            area_axis(context.plane, points)
            if origin is EdgeOrigin.PLATFORM_AREA
            else oriented(context.plane, points)
        )
        return PlatformEdge(
            track=track,
            origin=origin,
            axis=axis,
            length_m=context.plane.length_m(axis),
            platform_side=_platform_side(context, axis, track),
            provenance=context.provenance(
                kind,
                int(identifier),
                f"Axis and length computed by RailSpot from the mapped {origin}.",
            ),
        )
    except DomainError as error:
        message = f"{element}: {error}"
        raise OsmError(message) from error


def _edges(context: _Context, platforms: list[_Platform]) -> list[PlatformEdge]:
    extract = context.extract
    edge_ways = [
        way
        for way in extract.ways.values()
        if way.tags.get("railway") == "platform_edge" and _refs(way.tags.get("ref"))
    ]
    served = {track for way in edge_ways for track in _refs(way.tags.get("ref"))}
    edges = [
        _edge(context, f"way/{way.id}", track, EdgeOrigin.PLATFORM_EDGE, extract.points(way))
        for way in edge_ways
        for track in _refs(way.tags.get("ref"))
    ]
    for platform in platforms:
        points = tuple(extract.nodes[n] for n in platform.nodes if n in extract.nodes)
        origin = EdgeOrigin.PLATFORM_AREA if platform.area else EdgeOrigin.PLATFORM_LINE
        edges += [
            _edge(context, platform.element, track, origin, points)
            for track in platform.tracks
            if track not in served
        ]
    return edges


def _incline(value: str | None) -> Incline | None:
    """Whether a way goes up or down in its own direction, from its ``incline`` tag."""
    text = "" if value is None else value.strip().casefold()
    if text in {"up", "down"}:
        return Incline(text)
    slope = _SLOPE.fullmatch(text)
    if slope is None or float(slope.group(1).replace(",", ".")) == 0:
        return None
    return Incline.DOWN if slope.group(1).startswith("-") else Incline.UP


def _passage(tags: dict[str, str]) -> Passage | None:
    """Whether a way is an underpass or an overpass, from its ``tunnel`` and ``bridge`` tags."""
    if tags.get("tunnel") == "yes":
        return Passage.UNDERPASS
    if tags.get("bridge", "no") != "no":
        return Passage.OVERPASS
    return None


def _arcs(way: _Way) -> Iterable[tuple[int, int, Movement, Incline | None]]:
    """Each direction of travel between consecutive nodes of ``way``, its movement and incline."""
    conveying = way.tags.get("conveying")
    if conveying is not None and conveying != "no":
        movement = Movement.ESCALATOR
        forward, backward = conveying != "backward", conveying != "forward"
    else:
        movement = Movement.STAIRS if way.tags.get("highway") == "steps" else Movement.WALK
        forward = backward = True
    incline = _incline(way.tags.get("incline"))
    for start, end in zip(way.nodes, way.nodes[1:], strict=False):
        if forward:
            yield start, end, movement, incline
        if backward:
            yield end, start, movement, None if incline is None else incline.reverse


def _graph(
    context: _Context, platforms: list[_Platform]
) -> tuple[NavigationGraph, dict[str, frozenset[int]]]:
    extract = context.extract
    excluded = {
        node
        for way in extract.ways.values()
        if way.tags.get("railway") == "rail"
        for node in way.nodes
    } | {node for node, tags in extract.node_tags.items() if tags.get("railway") in CROSSINGS}
    walkways = {
        way.id: way
        for way in extract.ways.values()
        if way.tags.get("highway") in WALKWAYS
        and not ({way.tags.get("access"), way.tags.get("foot")} & CLOSED)
    }
    for platform in platforms:
        walkways.update({way.id: way for way in platform.walkways})
    arcs: list[Arc] = []
    for way in walkways.values():
        extract.points(way)
        wheelchair = {"yes": True, "no": False}.get(way.tags.get("wheelchair", ""))
        passage = _passage(way.tags)
        for start, end, movement, incline in _arcs(way):
            if start in excluded or end in excluded or start == end:
                continue
            length = context.plane.distance_m(extract.nodes[start], extract.nodes[end])
            arcs.append(
                Arc(
                    start,
                    end,
                    length,
                    movement,
                    wheelchair,
                    element=f"way/{way.id}",
                    incline=incline,
                    passage=passage,
                )
            )
    graph_nodes = {n for arc in arcs for n in (arc.source, arc.target)}
    lifts = frozenset(
        node
        for node, tags in extract.node_tags.items()
        if tags.get("highway") == "elevator" and node in graph_nodes
    )
    unusable = frozenset(
        node for node in lifts if extract.node_tags[node].get("wheelchair") == "no"
    )
    platform_nodes: dict[str, set[int]] = {}
    edge_ways = [way for way in extract.ways.values() if way.tags.get("railway") == "platform_edge"]
    for track, nodes in [
        *((t, p.nodes) for p in platforms for t in p.tracks),
        *((t, w.nodes) for w in edge_ways for t in _refs(w.tags.get("ref"))),
    ]:
        reachable = set(nodes) & graph_nodes
        if reachable:
            platform_nodes.setdefault(track, set()).update(reachable)
    graph = NavigationGraph(tuple(arcs), lifts=lifts, unusable_lifts=unusable)
    return graph, {track: frozenset(nodes) for track, nodes in platform_nodes.items()}


def read_osm(path: Path, station: str, location: GeoPoint, retrieved_at: datetime) -> StationLayout:
    """Read the Overpass extract at ``path`` into the layout of ``station``.

    ``location`` is the station's position, the origin of the local plane; ``retrieved_at`` is
    when the extract was downloaded.

    Raises:
        OsmError: if the file is not a readable extract or an element is inconsistent.
    """
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        message = f"cannot read {path}: {error.strerror}"
        raise OsmError(message) from error
    except json.JSONDecodeError as error:
        message = f"{path}: invalid JSON at line {error.lineno}: {error.msg}"
        raise OsmError(message) from error
    extract = _Extract(document)
    context = _Context(extract, LocalPlane(location), retrieved_at)
    platforms = [platform for platform in extract.platforms() if _beside_rail(context, platform)]
    graph, platform_nodes = _graph(context, platforms)
    positions = {
        node: extract.nodes[node] for node in graph.nodes | set().union(*platform_nodes.values())
    }
    return StationLayout(
        station=station,
        edges=tuple(_edges(context, platforms)),
        graph=graph,
        positions=positions,
        platform_nodes=platform_nodes,
        provenance=Provenance(
            source=SOURCE,
            retrieved_at=retrieved_at,
            observed_at=extract.base,
            status=Status.OBSERVED,
            validation=Validation.UNVERIFIED,
            note="Overpass API extract of the station's platforms, tracks and walkways.",
        ),
    )

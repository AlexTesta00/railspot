"""The layout of a station: its platform edges and its walkways (station digital twin).

Platform edges
    A platform edge is the side of a platform alongside one track. Its axis runs from the start
    of the edge to its end, along the mapped line. By convention the start is the end from which
    the chord of the axis points into the eastern half of the compass (a bearing in
    ``[0, 180)`` degrees from north), so the axis does not depend on the direction in which the
    map drew the way. A platform mapped as an area has the straight axis that joins its two
    vertices farthest apart, which is its extent along that direction.

Sides
    The side of a track on which a platform lies is seen looking along the axis from its start:
    ``left`` or ``right`` (:class:`~railspot_api.domain.rolling_stock.Side`).

Distance between platforms
    The straight distance between the platforms of two tracks is the distance between their
    nearest nodes: the points of the map that outline a platform or join it to a walkway. It is
    measured in the plane tangent to WGS 84 at the node of the layout with the lowest id, so that
    it does not depend on the order of the tracks; another tangent point within the station would
    change it by a few parts in ten thousand (:class:`~railspot_api.domain.geo.LocalPlane`), far
    less than what a plausible walk is allowed. Platforms that share a node are zero apart.

Limits
    Lengths are those of the platforms as mapped, not of the stretch where doors may open; for an
    area the axis is its longest diagonal, longer than the platform by about ``w^2 / (2 L)`` for a
    platform of length ``L`` and width ``w`` (0.1 m for 300 m by 8 m). Distances use the plane
    tangent to WGS 84 at the station (:class:`~railspot_api.domain.geo.LocalPlane`).
"""

import itertools
import math
from dataclasses import dataclass
from enum import StrEnum
lazy from collections.abc import Mapping, Sequence

from railspot_api.domain.checks import require_text
from railspot_api.domain.errors import DomainError
from railspot_api.domain.intervals import Interval
from railspot_api.domain.platform import MAX_PLATFORM_LENGTH_M
from railspot_api.domain.plausibility import WalkCheck
from railspot_api.domain.rolling_stock import Side
from railspot_api.domain.walk_steps import walk_steps
lazy from railspot_api.domain.geo import GeoPoint, LocalPlane
lazy from railspot_api.domain.navigation import NavigationGraph, Path
lazy from railspot_api.domain.provenance import Provenance, Sourced
lazy from railspot_api.domain.walk_steps import WalkStep

HALF_TURN_DEG = 180.0
ON_AXIS_M = 1e-6
"""Points nearer the axis than a micrometre are on it: rounding decides their side."""


class EdgeOrigin(StrEnum):
    """How the axis of a platform edge was obtained from the map."""

    PLATFORM_EDGE = "platform-edge"
    """A mapped platform edge."""
    PLATFORM_LINE = "platform-line"
    """A platform mapped as a line."""
    PLATFORM_AREA = "platform-area"
    """A platform mapped as an area: the axis joins its two vertices farthest apart."""


def bearing_deg(plane: LocalPlane, start: GeoPoint, end: GeoPoint) -> float:
    """Bearing of the chord from ``start`` to ``end``, clockwise from north, in ``[0, 360)``."""
    (x1, y1), (x2, y2) = plane.project(start), plane.project(end)
    return math.degrees(math.atan2(x2 - x1, y2 - y1)) % 360.0


def oriented(plane: LocalPlane, line: Sequence[GeoPoint]) -> tuple[GeoPoint, ...]:
    """``line`` from the start of its axis: its chord's bearing lies in ``[0, 180)`` degrees.

    Raises:
        DomainError: if the line has fewer than two distinct ends.
    """
    if len(line) < 2 or plane.distance_m(line[0], line[-1]) == 0:  # noqa: PLR2004 # A line has two ends.
        message = "an axis needs two distinct ends"
        raise DomainError(message)
    points = tuple(line)
    return points if bearing_deg(plane, points[0], points[-1]) < HALF_TURN_DEG else points[::-1]


def area_axis(plane: LocalPlane, vertices: Sequence[GeoPoint]) -> tuple[GeoPoint, GeoPoint]:
    """The straight axis of an area: its two vertices farthest apart, oriented.

    Raises:
        DomainError: if the area has fewer than two distinct vertices.
    """
    points = tuple(vertices)
    if len(points) < 2:  # noqa: PLR2004 # A line has two ends.
        message = "an area needs at least two vertices"
        raise DomainError(message)
    farthest = max(itertools.combinations(points, 2), key=lambda pair: plane.distance_m(*pair))
    start, end = oriented(plane, farthest)
    return start, end


def middle_of(plane: LocalPlane, line: Sequence[GeoPoint]) -> GeoPoint:
    """The point halfway along the polyline ``line``.

    Raises:
        DomainError: if the line has no length.
    """
    points = [plane.project(point) for point in line]
    lengths = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in itertools.pairwise(points)]
    remaining = math.fsum(lengths) / 2
    if remaining == 0:
        message = "a line without length has no middle"
        raise DomainError(message)
    for (a, b), length in zip(itertools.pairwise(points), lengths, strict=True):
        if remaining <= length and length > 0:
            share = remaining / length
            return plane.unproject(a[0] + share * (b[0] - a[0]), a[1] + share * (b[1] - a[1]))
        remaining -= length
    return line[-1]


def side_of(plane: LocalPlane, axis: Sequence[GeoPoint], point: GeoPoint) -> Side:
    """On which side of the axis ``point`` lies, looking along the axis from its start.

    The side is taken from the segment of the axis nearest to ``point``, so that it holds for
    curved axes too.

    Raises:
        DomainError: if ``point`` lies on the axis.
    """
    px, py = plane.project(point)
    best: tuple[float, float] | None = None
    for start, end in itertools.pairwise(plane.project(p) for p in axis):
        dx, dy = end[0] - start[0], end[1] - start[1]
        span = dx * dx + dy * dy
        if span == 0:
            continue
        share = min(1.0, max(0.0, ((px - start[0]) * dx + (py - start[1]) * dy) / span))
        distance = math.hypot(px - start[0] - share * dx, py - start[1] - share * dy)
        cross = dx * (py - start[1]) - dy * (px - start[0])
        if best is None or distance < best[0]:
            best = (distance, cross)
    if best is None or best[0] < ON_AXIS_M:
        message = "the point lies on the axis: no side"
        raise DomainError(message)
    return Side.LEFT if best[1] > 0 else Side.RIGHT


@dataclass(frozen=True, slots=True, kw_only=True)
class PlatformEdge:
    """The side of a platform alongside one track, as an axis from its start to its end."""

    track: str
    """Public number of the track, as on the departure boards."""
    origin: EdgeOrigin
    axis: tuple[GeoPoint, ...]
    length_m: float
    platform_side: Sourced[Side]
    """Side of the track on which the platform lies, looking along the axis."""
    provenance: Provenance
    """Where the geometry comes from and when it was obtained."""

    def __post_init__(self) -> None:
        """A track number, an axis of two points or more, and a plausible length."""
        require_text(self.track, "track number")
        if len(self.axis) < 2:  # noqa: PLR2004 # A line has two ends.
            message = f"the axis of the edge along track {self.track!r} needs two points"
            raise DomainError(message)
        if not math.isfinite(self.length_m) or not 0 < self.length_m <= MAX_PLATFORM_LENGTH_M:
            message = (
                f"the edge along track {self.track!r} must be in (0, {MAX_PLATFORM_LENGTH_M:g}] m "
                f"long, got {self.length_m!r}"
            )
            raise DomainError(message)


@dataclass(frozen=True, slots=True, eq=False)
class StationLayout:
    """A station's platform edges and walkways, from one extract of the map."""

    station: str
    edges: tuple[PlatformEdge, ...]
    graph: NavigationGraph
    positions: Mapping[int, GeoPoint]
    """Where each node of the graph lies."""
    platform_nodes: Mapping[str, frozenset[int]]
    """For each track number, the nodes of the graph on the platform alongside it."""
    provenance: Provenance

    def __post_init__(self) -> None:
        """Every platform has a node; every node of the graph and the platforms has a position."""
        empty = sorted(track for track, nodes in self.platform_nodes.items() if not nodes)
        if empty:
            message = f"platforms without a node in the layout of {self.station!r}: {empty}"
            raise DomainError(message)
        placed = set(self.positions)
        missing = sorted((self.graph.nodes | set().union(*self.platform_nodes.values())) - placed)
        if missing:
            message = f"nodes without a position in the layout of {self.station!r}: {missing[:5]}"
            raise DomainError(message)

    @property
    def tracks(self) -> tuple[str, ...]:
        """Track numbers that have a platform reachable on foot, in natural order."""
        return tuple(sorted(self.platform_nodes, key=track_order))

    def path(self, origin: str, destination: str, *, step_free: bool = False) -> Path | None:
        """The shortest walk from the platform of track ``origin`` to that of ``destination``.

        Returns ``None`` when the map connects no walkway between them (with ``step_free``, none
        without steps).

        Raises:
            DomainError: if a track has no platform reachable on foot in the layout.
        """
        self._require_tracks(origin, destination)
        return self.graph.shortest_path(
            self.platform_nodes[origin], self.platform_nodes[destination], step_free=step_free
        )

    def platform_distance_m(self, origin: str, destination: str) -> float:
        """The straight distance between the platforms of tracks ``origin`` and ``destination``.

        Raises:
            DomainError: if a track has no platform reachable on foot in the layout.
        """
        self._require_tracks(origin, destination)
        plane = self._plane()
        return _nearest_m(self._projected(plane, origin), self._projected(plane, destination))

    def platform_distances(self) -> dict[tuple[str, str], float]:
        """The straight distance between the platforms of every pair of tracks, in metres."""
        if not self.platform_nodes:
            return {}
        plane = self._plane()
        points = {track: self._projected(plane, track) for track in self.platform_nodes}
        distances: dict[tuple[str, str], float] = {}
        for origin, destination in itertools.combinations_with_replacement(points, 2):
            distance = _nearest_m(points[origin], points[destination])
            distances[origin, destination] = distances[destination, origin] = distance
        return distances

    def steps(self, path: Path) -> tuple[WalkStep, ...]:
        """The steps of a walk through this layout (:mod:`~railspot_api.domain.walk_steps`)."""
        tracks_at: dict[int, list[str]] = {}
        for track in self.tracks:
            for node in self.platform_nodes[track]:
                tracks_at.setdefault(node, []).append(track)
        return walk_steps(
            path,
            lifts=self.graph.lifts,
            tracks_at={node: tuple(tracks) for node, tracks in tracks_at.items()},
        )

    def _require_tracks(self, *tracks: str) -> None:
        for track in tracks:
            if track not in self.platform_nodes:
                message = f"track {track!r} has no platform reachable on foot in the map"
                raise DomainError(message)

    def _plane(self) -> LocalPlane:
        """The plane distances between platforms are measured in (see the module notes)."""
        return LocalPlane(self.positions[min(self.positions)])

    def _projected(self, plane: LocalPlane, track: str) -> list[tuple[float, float]]:
        return [plane.project(self.positions[node]) for node in self.platform_nodes[track]]


def _nearest_m(
    first: Sequence[tuple[float, float]], second: Sequence[tuple[float, float]]
) -> float:
    """The distance between the nearest two points of ``first`` and ``second``, in the plane."""
    return min(math.dist(a, b) for a in first for b in second)


def walk_checks(
    layout: StationLayout, *, step_free: bool = False
) -> dict[tuple[str, str], WalkCheck]:
    """The shortest walks between the platforms of every pair of tracks, checked for plausibility.

    Each walk is checked against the distance between its platforms
    (:mod:`~railspot_api.domain.plausibility`); pairs the map does not connect are left out.
    """
    distances = layout.platform_distances()
    return {
        pair: WalkCheck(length, distances[pair])
        for pair, length in walking_distances(layout, step_free=step_free).items()
    }


def walking_distances(
    layout: StationLayout, *, step_free: bool = False
) -> dict[tuple[str, str], float]:
    """The length of the shortest walk between the platforms of every pair of tracks.

    Pairs the map does not connect are left out; the walk from a platform to itself is zero.
    """
    walks: dict[tuple[str, str], float] = {}
    for origin, nodes in layout.platform_nodes.items():
        reached = layout.graph.distances(nodes, step_free=step_free)
        for destination, targets in layout.platform_nodes.items():
            lengths = [reached[node] for node in targets if node in reached]
            if lengths:
                walks[origin, destination] = min(lengths)
    return walks


def walk_bounds(
    layout: StationLayout, checks: Mapping[tuple[str, str], WalkCheck]
) -> dict[tuple[str, str], Interval]:
    """Bounds of the walk from anywhere on one track's platform to anywhere on another's.

    For each pair of ``checks`` (:func:`walk_checks`) whose walk is plausible, the lower bound is
    that walk, the shortest between the two platforms, from their nearest points. Where along each
    platform the walk starts and ends is unknown, so the upper bound adds the length of both
    platforms, ``d + L_a + L_b``, or is ``L_a`` along a single platform: a conservative bound, not
    an estimate. Implausible walks, pairs the map does not connect and tracks without a platform
    length are left out.
    """
    lengths: dict[str, float] = {}
    for edge in layout.edges:
        lengths[edge.track] = max(lengths.get(edge.track, 0.0), edge.length_m)
    bounds: dict[tuple[str, str], Interval] = {}
    for (origin, destination), check in checks.items():
        if not check.plausible or origin not in lengths or destination not in lengths:
            continue
        shortest = check.length_m
        upper = (
            lengths[origin]
            if origin == destination
            else shortest + lengths[origin] + lengths[destination]
        )
        bounds[origin, destination] = Interval(shortest, max(shortest, upper))
    return bounds


def track_order(track: str) -> tuple[bool, int, str]:
    """Order track numbers as people do: 2 before 10, numbered before unnumbered, then by text."""
    digits = "".join(itertools.takewhile(str.isdigit, track))
    return (not digits, int(digits) if digits else 0, track)

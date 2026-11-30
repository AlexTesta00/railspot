"""Pedestrian networks of stations and the shortest paths through them.

Graph
    Nodes are the places where walkways meet, identified by integers (the ids of the map's
    nodes). An arc joins two nodes in one direction along a walkway, a stair or an escalator; a
    two-way walkway is two arcs. Its length is measured along the ground in metres: the height
    climbed on stairs, escalators and lifts is not counted. Lifts are nodes where walkways on
    different levels meet.

Shortest paths
    Dijkstra's algorithm over the arc lengths, from any node of a set of origins to the nearest
    node of a set of destinations. Lengths are non-negative, so the first destination reached is
    the nearest; ties are broken by node id, so answers are reproducible.

Step-free paths
    A step-free path uses no stair and no escalator, no arc the map marks as unusable in a
    wheelchair, and no lift the map marks so. It is as step-free as the map says, no more.

What the map says about an arc
    Whether it goes up or down, in its own direction (:class:`Incline`), and whether it runs
    through an underpass or over an overpass (:class:`Passage`): known only where the map says.

Limits
    Length is not time: crowding, waiting for lifts and walking speed belong to the transfer
    engine. Only the walkways given to the graph exist for it; it never adds a connection.
"""

import heapq
import math
from dataclasses import dataclass, field
from enum import StrEnum
lazy from collections.abc import Collection

from railspot_api.domain.errors import DomainError


class Movement(StrEnum):
    """How an arc is travelled."""

    WALK = "walk"
    STAIRS = "stairs"
    ESCALATOR = "escalator"


STEPPED = frozenset({Movement.STAIRS, Movement.ESCALATOR})
"""Movements a step-free path never uses."""


class Incline(StrEnum):
    """Whether an arc goes up or down, travelled in its own direction."""

    UP = "up"
    DOWN = "down"

    @property
    def reverse(self) -> Incline:
        """The incline of the same stretch travelled the other way."""
        return Incline.DOWN if self is Incline.UP else Incline.UP


class Passage(StrEnum):
    """A walkway that runs under or over something, such as the tracks."""

    UNDERPASS = "underpass"
    OVERPASS = "overpass"


@dataclass(frozen=True, slots=True)
class Arc:
    """One direction along a walkway, stair or escalator between two nodes."""

    source: int
    target: int
    length_m: float
    movement: Movement
    wheelchair: bool | None
    """What the map says about wheelchair use: ``False`` when unusable, ``None`` when silent."""
    element: str | None = None
    """The map element the arc comes from, for example ``way/123``."""
    incline: Incline | None = None
    """Whether the arc goes up or down, if the map says."""
    passage: Passage | None = None
    """Whether the arc runs through an underpass or over an overpass, if the map says."""

    def __post_init__(self) -> None:
        """An arc joins two different nodes over a finite, non-negative length."""
        if self.source == self.target:
            message = f"an arc must join two different nodes, got {self.source} twice"
            raise DomainError(message)
        if not math.isfinite(self.length_m) or self.length_m < 0:
            message = f"arc length must be a finite, non-negative distance, got {self.length_m!r}"
            raise DomainError(message)

    @property
    def step_free(self) -> bool:
        """Whether a step-free path may use the arc."""
        return self.movement not in STEPPED and self.wheelchair is not False


@dataclass(frozen=True, slots=True)
class Path:
    """A walk from an origin to a destination: its nodes and the arcs between them."""

    nodes: tuple[int, ...]
    arcs: tuple[Arc, ...]

    @property
    def length_m(self) -> float:
        """Length along the ground, in metres."""
        return math.fsum(arc.length_m for arc in self.arcs)

    def count(self, movement: Movement) -> int:
        """Number of arcs travelled with ``movement``."""
        return sum(1 for arc in self.arcs if arc.movement is movement)


@dataclass(frozen=True, slots=True)
class NavigationGraph:
    """The walkways of a station."""

    arcs: tuple[Arc, ...]
    lifts: frozenset[int] = frozenset()
    """Nodes where a lift joins walkways on different levels."""
    unusable_lifts: frozenset[int] = frozenset()
    """Lifts the map marks as unusable in a wheelchair."""
    _outgoing: dict[int, list[Arc]] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        """Index the arcs by their source node."""
        if not self.unusable_lifts <= self.lifts:
            message = "an unusable lift must be one of the lifts"
            raise DomainError(message)
        outgoing: dict[int, list[Arc]] = {}
        for arc in self.arcs:
            outgoing.setdefault(arc.source, []).append(arc)
        object.__setattr__(self, "_outgoing", outgoing)

    @property
    def nodes(self) -> frozenset[int]:
        """Every node an arc starts or ends at."""
        return frozenset(n for arc in self.arcs for n in (arc.source, arc.target))

    def shortest_path(
        self, origins: Collection[int], destinations: Collection[int], *, step_free: bool = False
    ) -> Path | None:
        """The shortest path from any origin to the nearest destination, or ``None``.

        With ``step_free``, only arcs and lifts a step-free path may use are considered.

        Raises:
            DomainError: if there is no origin or no destination.
        """
        if not origins or not destinations:
            message = "a path needs at least one origin and one destination"
            raise DomainError(message)
        targets = frozenset(destinations)
        distance: dict[int, float] = {}
        previous: dict[int, Arc] = {}
        queue = [(0.0, node) for node in sorted(set(origins))]
        heapq.heapify(queue)
        tentative = dict.fromkeys(origins, 0.0)
        while queue:
            reached, node = heapq.heappop(queue)
            if node in distance:
                continue
            distance[node] = reached
            if node in targets:
                return self._path(node, previous)
            if step_free and node in self.unusable_lifts:
                continue
            for arc in self._outgoing.get(node, ()):
                if step_free and not arc.step_free:
                    continue
                candidate = reached + arc.length_m
                if arc.target not in distance and candidate < tentative.get(arc.target, math.inf):
                    tentative[arc.target] = candidate
                    previous[arc.target] = arc
                    heapq.heappush(queue, (candidate, arc.target))
        return None

    def distances(self, origins: Collection[int], *, step_free: bool = False) -> dict[int, float]:
        """The length of the shortest walk from any origin to every node it reaches.

        With ``step_free``, only arcs and lifts a step-free path may use are considered, as in
        :meth:`shortest_path`.
        """
        distance: dict[int, float] = {}
        queue = [(0.0, node) for node in sorted(set(origins))]
        heapq.heapify(queue)
        while queue:
            reached, node = heapq.heappop(queue)
            if node in distance:
                continue
            distance[node] = reached
            if step_free and node in self.unusable_lifts:
                continue
            for arc in self._outgoing.get(node, ()):
                if (not step_free or arc.step_free) and arc.target not in distance:
                    heapq.heappush(queue, (reached + arc.length_m, arc.target))
        return distance

    @staticmethod
    def _path(end: int, previous: dict[int, Arc]) -> Path:
        arcs: list[Arc] = []
        node = end
        while node in previous:
            arc = previous[node]
            arcs.append(arc)
            node = arc.source
        arcs.reverse()
        return Path(nodes=(node, *(arc.target for arc in arcs)), arcs=tuple(arcs))

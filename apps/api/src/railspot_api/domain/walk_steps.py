"""The steps of a walk between two platforms, as a passenger follows them (ADR-0024).

Steps
    A walk (:class:`~railspot_api.domain.navigation.Path`) is a sequence of arcs. Its steps group
    the consecutive arcs travelled the same way:

    - **walk**: walkways with the same passage (an underpass, an overpass or neither) along the
      platform of the same tracks, or of none; a walkway runs along a platform when both its ends
      are on that platform;
    - **stairs** and **escalator**: consecutive stairs, or escalators, are one step whatever the
      flights; the step goes up or down when every flight whose incline the map gives agrees,
      otherwise its direction is unknown;
    - **lift**: a lift the walk takes, of no length. A lift node passed along the same walkway is
      not taken, nor one at either end of the walk when the walk continues along the platform.

Short walks
    A walk shorter than :data:`SHORT_WALK_M`, such as the link between a platform and its stairs or
    a landing, is no step of its own when the walk has others: it joins the walk before or after
    it, if any, or else the next step (the previous one at the end). Steps that become neighbours
    and are travelled the same way merge. The lengths of the steps add up to the walk's.

Limits
    A step says what the map says, no more: no walking time, no level, no landmark. A walk begins
    at the point of the platform nearest to its next step, not where the passenger stands.
"""

import math
from dataclasses import dataclass, field, replace
from enum import StrEnum
lazy from collections.abc import Mapping

from railspot_api.domain.navigation import Arc, Incline, Movement, Passage, Path

SHORT_WALK_M = 10.0
"""Walks shorter than this, in metres, are links rather than steps (a presentation choice)."""


class StepKind(StrEnum):
    """What a passenger does in a step."""

    WALK = "walk"
    STAIRS = "stairs"
    ESCALATOR = "escalator"
    LIFT = "lift"


_KIND_OF = {
    Movement.WALK: StepKind.WALK,
    Movement.STAIRS: StepKind.STAIRS,
    Movement.ESCALATOR: StepKind.ESCALATOR,
}


@dataclass(frozen=True, slots=True)
class WalkStep:
    """One step of a walk."""

    kind: StepKind
    length_m: float
    """Length along the ground, in metres; a lift has none of its own."""
    incline: Incline | None = None
    """For stairs and escalators: up or down, when the map says so for every flight it describes."""
    passage: Passage | None = None
    """For a walk: through an underpass or over an overpass, when the map says so."""
    tracks: tuple[str, ...] = ()
    """For a walk along a platform: the tracks the platform serves."""


@dataclass(frozen=True, slots=True)
class _Draft:
    """A step being built: the inclines of every flight are kept until the steps are final."""

    kind: StepKind
    length_m: float
    inclines: frozenset[Incline] = field(default_factory=frozenset)
    passage: Passage | None = None
    tracks: tuple[str, ...] = ()

    def same_way(self, other: _Draft) -> bool:
        """Whether the two are travelled the same way and merge when they are neighbours."""
        if self.kind is not other.kind or self.kind is StepKind.LIFT:
            return False
        if self.kind is StepKind.WALK:
            return self.passage is other.passage and self.tracks == other.tracks
        return True

    def joined(self, other: _Draft) -> _Draft:
        """This step followed by ``other``, travelled the same way."""
        return replace(
            self,
            length_m=self.length_m + other.length_m,
            inclines=self.inclines | other.inclines,
        )

    def step(self) -> WalkStep:
        """The final step."""
        incline = next(iter(self.inclines)) if len(self.inclines) == 1 else None
        return WalkStep(self.kind, self.length_m, incline, self.passage, self.tracks)


def walk_steps(
    path: Path, *, lifts: frozenset[int], tracks_at: Mapping[int, tuple[str, ...]]
) -> tuple[WalkStep, ...]:
    """The steps of ``path``.

    ``lifts`` are the lift nodes of the network; ``tracks_at`` gives, for each node on a platform,
    the tracks the platform serves, in the order to show them. A walk of no arc has no step.
    """
    if not path.arcs:
        return ()
    drafts: list[_Draft] = []
    for index, node in enumerate(path.nodes):
        if node in lifts and _takes_lift(path, index, tracks_at):
            drafts.append(_Draft(StepKind.LIFT, 0.0))
        if index < len(path.arcs):
            drafts.append(_draft(path.arcs[index], tracks_at))
    return tuple(draft.step() for draft in _merged(_absorbed(_merged(drafts))))


def _draft(arc: Arc, tracks_at: Mapping[int, tuple[str, ...]]) -> _Draft:
    kind = _KIND_OF[arc.movement]
    if kind is StepKind.WALK:
        ends = set(tracks_at.get(arc.target, ()))
        tracks = tuple(track for track in tracks_at.get(arc.source, ()) if track in ends)
        return _Draft(kind, arc.length_m, passage=arc.passage, tracks=tracks)
    inclines = frozenset() if arc.incline is None else frozenset({arc.incline})
    return _Draft(kind, arc.length_m, inclines=inclines)


def _takes_lift(path: Path, index: int, tracks_at: Mapping[int, tuple[str, ...]]) -> bool:
    """Whether the walk takes the lift at its ``index``-th node."""
    if 0 < index < len(path.arcs):
        before, after = path.arcs[index - 1], path.arcs[index]
        return before.element is None or before.element != after.element
    adjacent = path.arcs[0] if index == 0 else path.arcs[-1]
    return not _draft(adjacent, tracks_at).tracks


def _merged(drafts: list[_Draft]) -> list[_Draft]:
    """Neighbours travelled the same way joined into one step."""
    merged: list[_Draft] = []
    for draft in drafts:
        if merged and merged[-1].same_way(draft):
            merged[-1] = merged[-1].joined(draft)
        else:
            merged.append(draft)
    return merged


def _absorbed(drafts: list[_Draft]) -> list[_Draft]:
    """Short walks joined to a neighbouring walk, or else to the next or the previous step."""
    steps = list(drafts)
    index = 0
    while index < len(steps):
        draft = steps[index]
        if len(steps) > 1 and draft.kind is StepKind.WALK and draft.length_m < SHORT_WALK_M:
            neighbours = [other for other in (index - 1, index + 1) if 0 <= other < len(steps)]
            walks = [other for other in neighbours if steps[other].kind is StepKind.WALK]
            target = walks[0] if walks else neighbours[-1]
            steps[target] = replace(
                steps[target], length_m=math.fsum((steps[target].length_m, draft.length_m))
            )
            del steps[index]
            index = max(index - 1, 0)
            continue
        index += 1
    return steps

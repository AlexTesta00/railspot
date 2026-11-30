"""The gaps of a station's map that keep walks between its platforms from being answered.

A walk between two platforms is missing where the walkways of the map do not join them, and
withheld where the map makes it implausible (:mod:`~railspot_api.domain.plausibility`). Both point
at the map: a walkway, stairs or a lift it lacks, or one it marks as closed. The gaps are listed
per station so that people can check them and fix the map; RailSpot never fixes them itself.

Groups
    Platforms are in one group when the map gives walks between them both ways, directly or
    through other platforms of the group; the map gives no walk, at least one way, between
    platforms of different groups. A station whose map joins every platform has one group.
    Missing pairs are found pair by pair, so they include those within a group, which a platform
    mapped in pieces the walkways do not join can cause. Shortest and step-free walks have groups
    of their own.

Pairs
    Pairs are unordered: an implausible pair is reported in the direction of its longer walk, the
    one the check withholds when only one direction is implausible.
"""

import itertools
from dataclasses import dataclass
lazy from collections.abc import Mapping, Sequence

from railspot_api.domain.station_layout import track_order, walk_checks
lazy from railspot_api.domain.plausibility import WalkCheck
lazy from railspot_api.domain.station_layout import StationLayout


@dataclass(frozen=True, slots=True)
class ImplausibleWalk:
    """A walk the map makes implausible between the platforms of two tracks."""

    origin: str
    destination: str
    check: WalkCheck


@dataclass(frozen=True, slots=True)
class WalkGaps:
    """The gaps of one kind of walk, shortest or step-free, at a station."""

    groups: tuple[tuple[str, ...], ...]
    """Tracks whose platforms the map joins both ways, the largest group first."""
    missing: tuple[tuple[str, str], ...]
    """Pairs of tracks the map gives no walk between, at least one way."""
    implausible: tuple[ImplausibleWalk, ...]
    """Pairs whose walk the map makes implausible, the farthest beyond the limit first."""

    def involving(self, track: str) -> tuple[int, int]:
        """How many missing and implausible pairs ``track`` is part of."""
        missing = sum(track in pair for pair in self.missing)
        implausible = sum(track in (walk.origin, walk.destination) for walk in self.implausible)
        return missing, implausible


@dataclass(frozen=True, slots=True)
class MapGaps:
    """What keeps the walks between the platforms of a station from being answered."""

    station: str
    tracks: tuple[str, ...]
    """Tracks with a platform reachable on foot, in natural order."""
    unreachable: tuple[str, ...]
    """Tracks with a mapped platform that no walkway reaches."""
    shortest: WalkGaps
    step_free: WalkGaps

    @property
    def pairs(self) -> int:
        """Unordered pairs of tracks with a platform reachable on foot."""
        return len(self.tracks) * (len(self.tracks) - 1) // 2


def map_gaps(layout: StationLayout) -> MapGaps:
    """The gaps of the map of ``layout``, for shortest and for step-free walks."""
    edged = {edge.track for edge in layout.edges}
    return MapGaps(
        station=layout.station,
        tracks=layout.tracks,
        unreachable=tuple(sorted(edged - set(layout.platform_nodes), key=track_order)),
        shortest=_gaps(layout.tracks, walk_checks(layout)),
        step_free=_gaps(layout.tracks, walk_checks(layout, step_free=True)),
    )


def _gaps(tracks: Sequence[str], checks: Mapping[tuple[str, str], WalkCheck]) -> WalkGaps:
    group_of = {track: frozenset({track}) for track in tracks}
    missing: list[tuple[str, str]] = []
    implausible: list[ImplausibleWalk] = []
    for origin, destination in itertools.combinations(tracks, 2):
        there, back = checks.get((origin, destination)), checks.get((destination, origin))
        if there is None or back is None:
            missing.append((origin, destination))
            continue
        joined = group_of[origin] | group_of[destination]
        group_of.update(dict.fromkeys(joined, joined))
        walk = (
            ImplausibleWalk(origin, destination, there)
            if there.length_m >= back.length_m
            else ImplausibleWalk(destination, origin, back)
        )
        if not walk.check.plausible:
            implausible.append(walk)
    groups = sorted(
        {tuple(sorted(group, key=track_order)) for group in group_of.values()},
        key=lambda group: (-len(group), track_order(group[0])),
    )
    implausible.sort(
        key=lambda walk: (
            walk.check.limit_m - walk.check.length_m,
            track_order(walk.origin),
            track_order(walk.destination),
        )
    )
    return WalkGaps(tuple(groups), tuple(missing), tuple(implausible))

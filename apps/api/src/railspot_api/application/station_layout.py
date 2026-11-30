"""Platforms and walking paths of the stations, from their layouts (station digital twin).

Layouts come from the OpenStreetMap layer (D-0041): imported by hand, one extract per station,
and shown with the ODbL attribution. A path is the shortest walk along the mapped walkways between
the platforms of two tracks; it is as reliable as the map, has not been checked on site and says
nothing about walking time (risk R-05). A walk the map makes implausible, against the distance
between the two platforms (:mod:`~railspot_api.domain.plausibility`), is withheld and said so.
"""

from dataclasses import dataclass, replace
from typing import Protocol

from railspot_api.application.errors import InvalidQueryError, NotFoundError
from railspot_api.domain.errors import DomainError
from railspot_api.domain.plausibility import ALLOWANCE_M, FACTOR, WalkCheck
from railspot_api.domain.provenance import Known, Provenance, Status, Unknown, Validation
from railspot_api.domain.sources import Need
from railspot_api.domain.walk_steps import StepKind
lazy from railspot_api.application.catalogue import Attribution, SourceRepository, StationRepository
lazy from railspot_api.domain.geo import GeoPoint
lazy from railspot_api.domain.navigation import Path
lazy from railspot_api.domain.provenance import Sourced
lazy from railspot_api.domain.sources import DataSource
lazy from railspot_api.domain.station_layout import PlatformEdge, StationLayout
lazy from railspot_api.domain.stations import Station
lazy from railspot_api.domain.walk_steps import WalkStep

LAYOUT_SOURCE = "openstreetmap"
NO_LAYOUT = Unknown(
    "No OpenStreetMap extract of this station has been imported (see the station layer procedure)."
)
LAYOUT_NEEDS = frozenset({Need.PLATFORM_GEOMETRY, Need.STATION_NAVIGATION})
PATH_NOTE = "Shortest walk computed by RailSpot along the mapped walkways; not checked on site."
CHECK_NOTE = (
    f"Shortest walk computed by RailSpot along the mapped walkways, against the straight distance "
    f"between the platforms: plausible up to {FACTOR:g} times that distance plus "
    f"{ALLOWANCE_M:g} m (D-0084); not checked on site."
)


class LayoutImportRefusedError(RuntimeError):
    """The layout may not be imported; the message says which rule refused it."""


def require_layout_importable(
    station_id: str, station: Station | None, source: DataSource | None
) -> GeoPoint:
    """Refuse layouts of unknown stations or of a source that may not feed them.

    Returns:
        The station's position, the origin of its local plane.

    Raises:
        LayoutImportRefusedError: if any rule is broken.
    """
    if station is None:
        message = f"station {station_id!r} is not in the catalogue: import the reference data first"
        raise LayoutImportRefusedError(message)
    if not isinstance(station.location, Known):
        message = f"station {station_id!r} has no known position to measure its layout from"
        raise LayoutImportRefusedError(message)
    if source is None or not source.enabled:
        message = f"source {LAYOUT_SOURCE!r} is not enabled in the registry"
        raise LayoutImportRefusedError(message)
    if not source.needs >= LAYOUT_NEEDS:
        message = f"source {LAYOUT_SOURCE!r} is not registered for platforms and station navigation"
        raise LayoutImportRefusedError(message)
    return station.location.value


class StationLayoutRepository(Protocol):
    """Reads the imported station layouts."""

    async def layout(self, station_id: str) -> StationLayout | None:
        """The layout of ``station_id``, or ``None`` if none was imported."""
        ...


@dataclass(frozen=True, slots=True)
class WalkingPath:
    """A walk between two platforms with where it goes."""

    path: Path
    points: tuple[GeoPoint, ...]
    """Positions of the nodes walked through, from the origin platform."""
    steps: tuple[WalkStep, ...]
    """The walk step by step (ADR-0024)."""

    @property
    def lifts(self) -> int:
        """Lifts the walk takes, as mapped."""
        return sum(step.kind is StepKind.LIFT for step in self.steps)


@dataclass(frozen=True, slots=True)
class PlatformsAnswer:
    """The platform edges of a station, with the attributions due."""

    station_id: str
    platforms: Sourced[tuple[PlatformEdge, ...]]
    attributions: tuple[Attribution, ...]


@dataclass(frozen=True, slots=True)
class PathAnswer:
    """The walk between the platforms of two tracks, with the attributions due."""

    station_id: str
    origin: str
    destination: str
    step_free: bool
    path: Sourced[WalkingPath]
    """The walk, or why there is none: an implausible walk is withheld."""
    check: Sourced[WalkCheck]
    """The walk the map gives against the distance between the platforms, or why there is none."""
    attributions: tuple[Attribution, ...]


class StationLayouts:
    """Answers questions about the platforms and walkways of the stations."""

    def __init__(
        self,
        stations: StationRepository,
        layouts: StationLayoutRepository,
        sources: SourceRepository,
    ) -> None:
        """Read through the given repositories."""
        self._stations = stations
        self._layouts = layouts
        self._sources = sources

    async def _layout(self, station_id: str) -> Sourced[StationLayout]:
        if await self._stations.get(station_id) is None:
            raise NotFoundError(resource="station", identifier=station_id)
        layout = await self._layouts.layout(station_id)
        if layout is None:
            return NO_LAYOUT
        policy = await self._sources.display_policy()
        return policy.show(Known(layout, layout.provenance))

    async def platforms(self, station_id: str) -> PlatformsAnswer:
        """The platform edges of the station, or why none can be shown.

        Raises:
            NotFoundError: if the station is not in the catalogue.
        """
        layout = await self._layout(station_id)
        if not isinstance(layout, Known):
            return PlatformsAnswer(station_id, layout, ())
        return PlatformsAnswer(
            station_id,
            Known(layout.value.edges, layout.provenance),
            tuple(await self._sources.attributions({LAYOUT_SOURCE})),
        )

    async def path(
        self, station_id: str, origin: str, destination: str, *, step_free: bool
    ) -> PathAnswer:
        """The shortest walk between the platforms of tracks ``origin`` and ``destination``.

        Raises:
            NotFoundError: if the station is not in the catalogue.
            InvalidQueryError: if a track has no platform reachable on foot in the layout.
        """
        sourced = await self._layout(station_id)
        if not isinstance(sourced, Known):
            return PathAnswer(station_id, origin, destination, step_free, sourced, sourced, ())
        layout = sourced.value
        try:
            path = layout.path(origin, destination, step_free=step_free)
        except DomainError as error:
            raise InvalidQueryError(str(error)) from error
        attributions = tuple(await self._sources.attributions({LAYOUT_SOURCE}))
        if path is None:
            kind = "step-free walkway" if step_free else "walkway"
            reason = Unknown(
                f"The map connects no {kind} between the platforms of tracks "
                f"{origin!r} and {destination!r}."
            )
            return PathAnswer(
                station_id, origin, destination, step_free, reason, reason, attributions
            )
        provenance = Provenance(
            source=LAYOUT_SOURCE,
            retrieved_at=layout.provenance.retrieved_at,
            observed_at=layout.provenance.observed_at,
            status=Status.INFERRED,
            validation=Validation.UNVERIFIED,
            note=PATH_NOTE,
        )
        check = WalkCheck(path.length_m, layout.platform_distance_m(origin, destination))
        checked = Known(check, replace(provenance, note=CHECK_NOTE))
        if not check.plausible:
            withheld = Unknown(implausible_reason(check))
            return PathAnswer(
                station_id, origin, destination, step_free, withheld, checked, attributions
            )
        walk = WalkingPath(
            path=path,
            points=tuple(layout.positions[node] for node in path.nodes),
            steps=layout.steps(path),
        )
        return PathAnswer(
            station_id,
            origin,
            destination,
            step_free,
            Known(walk, provenance),
            checked,
            attributions,
        )


def implausible_reason(check: WalkCheck) -> str:
    """Why an implausible walk is withheld, with its figures rounded to the metre."""
    return (
        f"The map gives a walk of {check.length_m:.0f} m between platforms "
        f"{check.distance_m:.0f} m apart, longer than the {check.limit_m:.0f} m a plausible "
        f"walk may measure ({FACTOR:g} times the distance plus {ALLOWANCE_M:g} m): a connection "
        "is probably missing from the map."
    )

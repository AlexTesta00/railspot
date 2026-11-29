"""Station catalogue, coverage register and attributions: read-only use cases."""

from dataclasses import dataclass
from typing import Protocol
lazy from collections.abc import Iterable

from railspot_api.application.errors import InvalidQueryError, NotFoundError
from railspot_api.domain.stations import search_key
lazy from railspot_api.application.display import DisplayPolicy
lazy from railspot_api.domain.coverage import CoverageRegister
lazy from railspot_api.domain.geo import GeoPoint
lazy from railspot_api.domain.stations import Station

MIN_QUERY_LENGTH = 2
MAX_RADIUS_M = 50_000.0
MAX_RESULTS = 50


@dataclass(frozen=True, slots=True)
class Attribution:
    """Credit a source's licence requires wherever its data is shown."""

    source: str
    text: str
    licence: str
    licence_url: str | None


@dataclass(frozen=True, slots=True)
class StationQuery:
    """A station search by name, by proximity, or both.

    ``radius_m`` is a great-circle distance on the WGS 84 spheroid, in metres.
    """

    text: str | None
    near: GeoPoint | None
    radius_m: float
    limit: int

    def __post_init__(self) -> None:
        """Bound the query so that every answer stays cheap."""
        if self.text is None and self.near is None:
            message = "search by name, by position, or both"
            raise InvalidQueryError(message)
        if self.text is not None and len(search_key(self.text)) < MIN_QUERY_LENGTH:
            message = f"the name must have at least {MIN_QUERY_LENGTH} letters or digits"
            raise InvalidQueryError(message)
        if not 0 < self.radius_m <= MAX_RADIUS_M:
            message = f"the radius must be within 0 and {MAX_RADIUS_M:g} m"
            raise InvalidQueryError(message)
        if not 1 <= self.limit <= MAX_RESULTS:
            message = f"the limit must be within 1 and {MAX_RESULTS}"
            raise InvalidQueryError(message)

    @property
    def key(self) -> str | None:
        """The matching key of the name, if any."""
        return None if self.text is None else search_key(self.text)


@dataclass(frozen=True, slots=True)
class StationMatch:
    """A station found by a search, with its distance from the searched point (metres)."""

    station: Station
    distance_m: float | None


class StationRepository(Protocol):
    """Reads the station catalogue."""

    async def search(self, query: StationQuery) -> list[StationMatch]:
        """Stations matching ``query``: nearest first, then by name."""
        ...

    async def get(self, station_id: str) -> Station | None:
        """The station with ``station_id``, if any."""
        ...


class CoverageRepository(Protocol):
    """Reads the coverage register."""

    async def register(self, station_id: str | None) -> CoverageRegister | None:
        """Entries of one station, or of all; ``None`` when no register was imported."""
        ...


class SourceRepository(Protocol):
    """Reads the source registry: attribution texts and authorizations."""

    async def attributions(self, source_ids: Iterable[str]) -> list[Attribution]:
        """Attributions required by the given sources, ordered by source id."""
        ...

    async def display_policy(self) -> DisplayPolicy:
        """Which sources' values may be shown, from their authorizations."""
        ...


class Catalogue:
    """Station search and coverage, each answer with the attributions it requires."""

    def __init__(
        self,
        stations: StationRepository,
        coverage: CoverageRepository,
        sources: SourceRepository,
    ) -> None:
        """Read through the given repositories."""
        self._stations = stations
        self._coverage = coverage
        self._sources = sources

    async def search(self, query: StationQuery) -> tuple[list[StationMatch], list[Attribution]]:
        """Search the catalogue; values RailSpot may not show are withheld."""
        policy = await self._sources.display_policy()
        matches = [
            StationMatch(policy.station(match.station), match.distance_m)
            for match in await self._stations.search(query)
        ]
        sources = {source for match in matches for source in match.station.sources()}
        return matches, await self._sources.attributions(sources)

    async def station(self, station_id: str) -> tuple[Station, list[Attribution]]:
        """One station.

        Raises:
            NotFoundError: if the catalogue has no such station.
        """
        station = await self._stations.get(station_id)
        if station is None:
            raise NotFoundError(resource="station", identifier=station_id)
        shown = (await self._sources.display_policy()).station(station)
        return shown, await self._sources.attributions(shown.sources())

    async def coverage(self, station_id: str | None) -> CoverageRegister:
        """The coverage register, for one station or for all.

        Raises:
            NotFoundError: if the station is unknown, or no register was imported.
        """
        if station_id is not None and await self._stations.get(station_id) is None:
            raise NotFoundError(resource="station", identifier=station_id)
        register = await self._coverage.register(station_id)
        if register is None:
            raise NotFoundError(resource="coverage register", identifier="current")
        return register

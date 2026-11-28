"""Stations, the domain form of ``data/schemas/station.schema.json``."""

import re
import unicodedata
from dataclasses import dataclass

from railspot_api.domain.checks import require_slug, require_text
from railspot_api.domain.errors import DomainError
from railspot_api.domain.provenance import Known, Sourced, sources_of
lazy from railspot_api.domain.geo import GeoPoint

_OSM_ELEMENT = re.compile(r"(?:node|way|relation)/[0-9]+")
_UIC_STATION_CODE = re.compile(r"83[0-9]{5}")
_WORD = re.compile(r"\w+")


def search_key(text: str) -> str:
    """Normalise a name for matching: no case, no accents, no punctuation, single spaces.

    ``"Firenze S. M. Novella"`` and ``"firenze s m novella"`` share a key, and so do ``"Città"``
    and ``"CITTA"``. The key is only for matching; names are always shown as the source spells
    them.
    """
    decomposed = unicodedata.normalize("NFKD", text)
    unaccented = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(_WORD.findall(unaccented.casefold()))


def _require_pattern(value: Sourced[str], pattern: re.Pattern[str], what: str) -> None:
    if isinstance(value, Known) and not pattern.fullmatch(value.value):
        message = f"{what} {value.value!r} has an invalid format"
        raise DomainError(message)


@dataclass(frozen=True, slots=True, kw_only=True)
class StationIdentifiers:
    """External identifiers of a station, each with its provenance."""

    osm: Sourced[str]
    """OpenStreetMap element, as ``type/id``."""
    uic: Sourced[str]
    """UIC station code: seven digits, country code 83 for Italy."""
    rinf: Sourced[str]
    """Operational point identifier in the EU Register of Infrastructure."""

    def __post_init__(self) -> None:
        """Validate the formats of the known identifiers."""
        _require_pattern(self.osm, _OSM_ELEMENT, "OpenStreetMap element")
        _require_pattern(self.uic, _UIC_STATION_CODE, "UIC station code")
        if isinstance(self.rinf, Known):
            require_text(self.rinf.value, "RINF identifier")


@dataclass(frozen=True, slots=True, kw_only=True)
class Station:
    """A station of the catalogue.

    ``location`` is the position of the station as mapped by its source, not of any platform.
    """

    id: str
    pilot: bool
    name: Sourced[str]
    location: Sourced[GeoPoint]
    identifiers: StationIdentifiers

    def __post_init__(self) -> None:
        """Validate the id and the name."""
        require_slug(self.id, "station id")
        if isinstance(self.name, Known):
            require_text(self.name.value, f"name of station {self.id!r}")

    @property
    def search_key(self) -> str | None:
        """The matching key of the name, or ``None`` when the name is unknown."""
        return search_key(self.name.value) if isinstance(self.name, Known) else None

    def sources(self) -> frozenset[str]:
        """Ids of every source behind the station's known values."""
        identifiers = self.identifiers
        return sources_of(
            self.name, self.location, identifiers.osm, identifiers.uic, identifiers.rinf
        )

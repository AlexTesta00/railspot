"""The coverage register, the domain form of ``data/schemas/coverage.schema.json``.

Timetable, real-time, platform-assignment, formation, platform-geometry and station-navigation
coverage are always kept apart: RailSpot never claims a station is "supported" as a whole.
"""

from dataclasses import dataclass
from enum import StrEnum
lazy from datetime import date

from railspot_api.domain.checks import require_slug, require_text
from railspot_api.domain.errors import DomainError


class Dimension(StrEnum):
    """What a coverage entry is about."""

    TIMETABLE = "timetable"
    REALTIME = "realtime"
    PLATFORM_ASSIGNMENT = "platform-assignment"
    FORMATION = "formation"
    PLATFORM_GEOMETRY = "platform-geometry"
    STATION_NAVIGATION = "station-navigation"


class CoverageStatus(StrEnum):
    """How far a dimension is covered at a station, from no source to measured accuracy."""

    NONE = "none"
    CANDIDATE = "candidate"
    AUTHORIZED = "authorized"
    INTEGRATED = "integrated"
    VALIDATED = "validated"


@dataclass(frozen=True, slots=True, kw_only=True)
class CoverageEntry:
    """Coverage of one dimension at one station, with the sources it relies on."""

    station: str
    dimension: Dimension
    status: CoverageStatus
    sources: tuple[str, ...]
    note: str

    def __post_init__(self) -> None:
        """``none`` has no source; every other status names at least one, without repeats."""
        require_slug(self.station, "coverage station")
        for source in self.sources:
            require_slug(source, "coverage source")
        require_text(self.note, "coverage note")
        if len(set(self.sources)) != len(self.sources):
            message = f"coverage of {self.station!r} / {self.dimension} repeats a source"
            raise DomainError(message)
        if (self.status is CoverageStatus.NONE) != (not self.sources):
            message = (
                f"coverage of {self.station!r} / {self.dimension}: status {self.status} "
                "requires no source when none, and at least one otherwise"
            )
            raise DomainError(message)


@dataclass(frozen=True, slots=True)
class CoverageRegister:
    """All coverage entries, as of a date."""

    as_of: date
    entries: tuple[CoverageEntry, ...]

    def __post_init__(self) -> None:
        """Each station has at most one entry per dimension."""
        seen: set[tuple[str, Dimension]] = set()
        for entry in self.entries:
            key = (entry.station, entry.dimension)
            if key in seen:
                message = f"duplicate coverage entry for {entry.station!r} / {entry.dimension}"
                raise DomainError(message)
            seen.add(key)

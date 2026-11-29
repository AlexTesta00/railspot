"""Which values the API may show, given the reuse terms of their sources.

A value is shown only when the registry entry of its source has an authorization of
``not-required`` (the published licence suffices), ``obtained`` (written authorization on file) or
``not-applicable`` (RailSpot's own data). Any other value is replaced by an explicit unknown that
says why (licence register, ADR-0010): RailSpot may keep such data for development, but not show
them.
"""

from dataclasses import dataclass, replace
from typing import Any

from railspot_api.domain.provenance import Known, Sourced, Unknown
from railspot_api.domain.sources import Authorization
lazy from railspot_api.domain.rolling_stock import UnitType
lazy from railspot_api.domain.stations import Station

DISPLAYABLE_AUTHORIZATIONS = frozenset(
    {Authorization.NOT_REQUIRED, Authorization.OBTAINED, Authorization.NOT_APPLICABLE}
)


@dataclass(frozen=True, slots=True)
class DisplayPolicy:
    """The sources whose values may be shown."""

    displayable: frozenset[str]

    def allows(self, source_id: str) -> bool:
        """Whether values of ``source_id`` may be shown."""
        return source_id in self.displayable

    def show[T](self, value: Sourced[T]) -> Sourced[T]:
        """``value`` itself, or an unknown when its source may not be shown."""
        if isinstance(value, Known) and not self.allows(value.provenance.source):
            return Unknown(
                f"Withheld: RailSpot may not show data of source {value.provenance.source!r} "
                "until its reuse terms are confirmed."
            )
        return value

    def station(self, station: Station) -> Station:
        """``station`` with every value of a non-displayable source withheld."""
        identifiers = station.identifiers
        shown: dict[str, Any] = {
            "osm": self.show(identifiers.osm),
            "uic": self.show(identifiers.uic),
            "rinf": self.show(identifiers.rinf),
        }
        return replace(
            station,
            name=self.show(station.name),
            location=self.show(station.location),
            identifiers=replace(identifiers, **shown),
        )

    def unit_type(self, unit_type: UnitType) -> UnitType:
        """``unit_type`` with every value of a non-displayable source withheld."""
        return replace(
            unit_type,
            name=self.show(unit_type.name),
            length=self.show(unit_type.length),
            car_count=self.show(unit_type.car_count),
            cars=self.show(unit_type.cars),
            wikidata=self.show(unit_type.wikidata),
        )

import dataclasses
from pathlib import Path

import pytest

from railspot_api.application.station_layout import (
    LayoutImportRefusedError,
    require_layout_importable,
)
from railspot_api.domain.provenance import Known, Unknown
from railspot_api.domain.sources import Need
from railspot_api.infrastructure.reference_files import read_reference_data

DATA = read_reference_data(Path(__file__).resolve().parents[3] / "data")
BRESCIA = next(station for station in DATA.stations if station.id == "brescia")
OSM = next(source for source in DATA.registry.sources if source.id == "openstreetmap")


def test_an_enabled_map_source_gives_the_station_position() -> None:
    assert isinstance(BRESCIA.location, Known)
    assert require_layout_importable("brescia", BRESCIA, OSM) == BRESCIA.location.value


@pytest.mark.parametrize(
    ("station", "source", "message"),
    [
        (None, OSM, "not in the catalogue"),
        (dataclasses.replace(BRESCIA, location=Unknown("Not mapped.")), OSM, "no known position"),
        (BRESCIA, None, "is not enabled"),
        (BRESCIA, dataclasses.replace(OSM, enabled=False), "is not enabled"),
        (
            BRESCIA,
            dataclasses.replace(OSM, needs=frozenset({Need.STATION_IDENTITY})),
            "not registered",
        ),
    ],
    ids=["unknown-station", "no-position", "no-source", "disabled", "wrong-needs"],
)
def test_layouts_are_refused_when_a_rule_is_broken(
    station: object, source: object, message: str
) -> None:
    with pytest.raises(LayoutImportRefusedError, match=message):
        require_layout_importable("brescia", station, source)  # type: ignore[arg-type] # Test cases.

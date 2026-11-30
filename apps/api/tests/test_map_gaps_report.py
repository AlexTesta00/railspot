import asyncio
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from map_gaps_testing import ORIGIN, PLANE, gappy_layout
from railspot_api.application.map_gaps import MapGapsRefusedError, map_gaps_report
from railspot_api.domain.navigation import Arc, Movement, NavigationGraph
from railspot_api.domain.provenance import Known, Provenance, Status, Unknown
from railspot_api.domain.station_layout import StationLayout
from railspot_api.domain.stations import Station, StationIdentifiers
lazy from railspot_api.application.catalogue import StationMatch, StationQuery

CATALOGUE = Provenance(
    source="openstreetmap", retrieved_at=datetime(2026, 11, 28, tzinfo=UTC), status=Status.OBSERVED
)


def _station(station_id: str, name: str | None) -> Station:
    return Station(
        id=station_id,
        pilot=True,
        name=Unknown("Not named.") if name is None else Known(name, CATALOGUE),
        location=Known(ORIGIN, CATALOGUE),
        identifiers=StationIdentifiers(
            osm=Unknown("Not mapped."), uic=Unknown("Not mapped."), rinf=Unknown("Not mapped.")
        ),
    )


class Memory:
    """The station catalogue and the imported layouts of the tests."""

    def __init__(self, layouts: dict[str, StationLayout]) -> None:
        """Three stations, with the given layouts."""
        self.layouts = layouts
        self.stations = {
            "alfa": _station("alfa", "Alfa Centrale"),
            "beta": _station("beta", None),
            "gamma": _station("gamma", "Gamma"),
        }

    async def search(self, query: StationQuery) -> list[StationMatch]:
        """Not needed by the report."""
        raise NotImplementedError(query)

    async def get(self, station_id: str) -> Station | None:
        """The station with ``station_id``, if any."""
        return self.stations.get(station_id)

    async def layout(self, station_id: str) -> StationLayout | None:
        """The layout of ``station_id``, if any."""
        return self.layouts.get(station_id)


def _report(memory: Memory, *station_ids: str) -> str:
    return asyncio.run(map_gaps_report(station_ids, memory, memory))


def _chain(station: str, tracks: int, *, isolated: bool = True) -> StationLayout:
    """``tracks`` platforms 10 m apart in a row and, if ``isolated``, one no walkway joins."""
    arcs = tuple(
        arc
        for node in range(1, tracks)
        for arc in (
            Arc(node, node + 1, 10.0, Movement.WALK, None),
            Arc(node + 1, node, 10.0, Movement.WALK, None),
        )
    )
    nodes = range(1, tracks + 1 + isolated)
    return StationLayout(
        station=station,
        edges=(),
        graph=NavigationGraph(arcs),
        positions={node: PLANE.unproject(0, 10 * node) for node in nodes},
        platform_nodes={str(node): frozenset({node}) for node in nodes},
        provenance=replace(
            gappy_layout().provenance, observed_at=datetime(2026, 11, 29, 9, tzinfo=UTC)
        ),
    )


def test_the_report_lists_the_gaps_of_each_station_with_the_attribution() -> None:
    report = _report(Memory({"alfa": gappy_layout()}), "alfa")

    prose = [line for line in report.splitlines() if not line.startswith("|")]
    flat = " ".join(report.split())
    assert report.startswith("# Gaps of the station maps\n")
    assert max(len(line) for line in prose) <= 100
    assert "Map data © OpenStreetMap contributors, under the Open Database Licence 1.0" in flat
    assert "plus 400 m, which RailSpot withholds as implausible (D-0084)" in flat
    assert "| Alfa Centrale | 5 | 10 | 4 | 3 | 8 | 1 |" in report
    assert "## Alfa Centrale Layout `alfa`: extract retrieved on 2026-11-29 at 10:02 UTC. -" in flat
    for item in (
        "Platforms that no walkway reaches: `9` ([way/909](https://www.openstreetmap.org/way/909)).",
        "Shortest walks: the walkways join the platforms in 2 groups: `1`, `2`, `3`, `4`; `10`.",
        "Step-free walks: the walkways join the platforms in 3 groups: `1`, `2`; `3`, `4`; `10`.",
        "Pairs of tracks without a walk: 4 of 10; without a step-free walk: 8 of 10.",
        "Pairs with an implausible walk: 3 of 10; step-free: 1 of 10.",
    ):
        assert f"- {item}" in flat
    walks = [line for line in report.splitlines() if line.startswith(("| shortest", "| step-free"))]
    assert walks == [
        "| shortest | 3 | 4 | 1000 m | 10 m | 430 m |",
        "| shortest | 2 | 4 | 1010 m | 20 m | 460 m |",
        "| shortest | 1 | 4 | 1020 m | 30 m | 490 m |",
        "| step-free | 3 | 4 | 1000 m | 10 m | 430 m |",
    ]
    assert "| 4 | 1 | 3 | 3 | 1 | [way/904](https://www.openstreetmap.org/way/904) |" in report
    assert report.endswith("|\n")


def test_stations_without_gaps_or_name_and_long_groups_are_told_plainly() -> None:
    memory = Memory({"beta": _chain("beta", 2, isolated=False), "gamma": _chain("gamma", 12)})

    report = _report(memory, "beta", "gamma")

    flat = " ".join(report.split())
    assert "## beta Layout `beta`" in flat
    assert "map data as of 2026-11-29 at 09:00 UTC" in flat
    assert "No gap: every walk between two platforms is found and plausible." in flat
    assert "the walkways join the platforms in 2 groups: `13`; the 12 other tracks." in flat
    assert report.index("## beta") < report.index("## Gamma")


@pytest.mark.parametrize(
    ("station_id", "message"),
    [
        ("atlantis", "station 'atlantis' is not in the catalogue"),
        ("gamma", "station 'gamma' has no imported OpenStreetMap layout"),
    ],
)
def test_the_report_refuses_stations_it_cannot_read(station_id: str, message: str) -> None:
    with pytest.raises(MapGapsRefusedError, match=message):
        _report(Memory({"alfa": gappy_layout()}), "alfa", station_id)

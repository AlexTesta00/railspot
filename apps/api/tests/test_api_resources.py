"""The /api/v1 resources over in-memory repositories (no database)."""

import asyncio
import logging
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from zoneinfo import ZoneInfo
lazy from collections.abc import Callable, Collection, Iterable

import pytest
from fastapi.testclient import TestClient
lazy from httpx2 import Response

from live_testing import Clock, Reader, Registry, never
from observation_testing import MemoryObservationStore
from railspot_api.application.catalogue import Attribution, Catalogue, StationMatch, StationQuery
from railspot_api.application.coach_positions import (
    NOT_VALID_TOGETHER,
    Alternative,
    CoachPositionQueries,
    StopInputRepository,
    StopInputs,
    UncoveredStopInputs,
)
from railspot_api.application.connections import ConnectionQueries
from railspot_api.application.display import DISPLAYABLE_AUTHORIZATIONS, DisplayPolicy
from railspot_api.application.errors import InvalidQueryError, NotFoundError
from railspot_api.application.live import (
    FailureKind,
    LiveData,
    LiveFeedConfig,
    LiveFeedPoller,
    LiveSourceError,
)
from railspot_api.application.observations import (
    NOTICE_VERSION,
    ObservationRetention,
    Observations,
)
from railspot_api.application.rolling_stock import RollingStockCatalogue
from railspot_api.application.services import Services
from railspot_api.application.station_layout import NO_LAYOUT, StationLayouts
from railspot_api.application.timetable import (
    ScheduledRun,
    Timetable,
    TimetableQueries,
    TrainRunAnswer,
)
from railspot_api.application.walking_speeds import WALKING_SPEEDS
from railspot_api.domain.coverage import CoverageRegister
from railspot_api.domain.errors import DomainError
from railspot_api.domain.geo import GeoPoint
from railspot_api.domain.intervals import Interval
from railspot_api.domain.live import (
    FreshnessPolicy,
    LiveFeed,
    RunUpdate,
    StatedDelay,
    StopUpdate,
    StopUpdateKind,
)
from railspot_api.domain.navigation import Arc, Movement, NavigationGraph
from railspot_api.domain.placement import Direction, StoppingPosition
from railspot_api.domain.platform import PlatformAxis, Sector
from railspot_api.domain.provenance import (
    Known,
    Provenance,
    Status,
    UncertaintyRange,
    Unit,
    Unknown,
    UnknownUncertainty,
)
from railspot_api.domain.rolling_stock import (
    CarGeometry,
    DoorGeometry,
    Side,
    UnitGeometry,
    UnitType,
)
from railspot_api.domain.service_time import ServiceTime
from railspot_api.domain.station_layout import EdgeOrigin, PlatformEdge
from railspot_api.domain.timetable import Mode, ScheduledStop, ScheduledTrip, run_on
from railspot_api.http.schemas import (
    ProvenanceModel,
    SourcedCount,
    SourcedGeometry,
    SourcedPoint,
    UncertaintyModel,
)
from railspot_api.infrastructure.osm import read_osm
from railspot_api.infrastructure.reference_files import ReferenceData, read_reference_data
from railspot_api.main import REQUEST_BURST, create_app
from railspot_api.settings import Settings
from station_testing import (
    ISLAND_AXIS_M,
    ORIGIN,
    PLANE,
    SHORTEST_1_TO_3_M,
    STEP_FREE_1_TO_3_M,
    write_station,
)
from train_testing import fixture, synthetic_formations
lazy from railspot_api.domain.station_layout import StationLayout
lazy from railspot_api.domain.stations import Station
lazy from railspot_api.domain.timetable import Call, TrainRun

REPOSITORY_DATA = Path(__file__).resolve().parents[3] / "data"


class ProvenanceModelSource:
    """A provenance for values rendered in the tests."""

    WIKIDATA = Provenance(
        source="wikidata", retrieved_at=datetime(2026, 11, 29, tzinfo=UTC), status=Status.OBSERVED
    )


ROME = ZoneInfo("Europe/Rome")
TIMETABLE = Timetable(
    source="trenord-gtfs",
    retrieved_at=datetime(2026, 11, 28, 21, 54, tzinfo=UTC),
    first_service_date=date(2026, 7, 26),
    last_service_date=date(2026, 12, 12),
    timezone=ROME,
)
TRIP = ScheduledTrip(
    trip_id="2612-2026",
    operator="Synthetic Rail",
    numbers=("2612",),
    mode=Mode.RAIL,
    route="S9",
    headsign="Gamma",
    stops=(
        ScheduledStop(
            sequence=1,
            stop_id="S1",
            stop_name="Alpha",
            location=GeoPoint(45.4858786, 9.2042617),
            arrival=None,
            departure=ServiceTime.parse("23:50:00"),
        ),
        ScheduledStop(
            sequence=2,
            stop_id="S3",
            stop_name="Gamma",
            location=None,
            arrival=ServiceTime.parse("24:40:00"),
            departure=None,
        ),
    ),
)


class InMemory:
    """The repositories of the application layer, over the repository's reference files."""

    def __init__(self, data: ReferenceData, trips: tuple[ScheduledTrip, ...] = ()) -> None:
        """Serve ``data`` and the synthetic trips, with no station layout until a test adds one."""
        self.data = data
        self.trips = (TRIP, *trips)
        self.layouts: dict[str, StationLayout] = {}

    async def layout(self, station_id: str) -> StationLayout | None:
        """The layout a test added for ``station_id``."""
        return self.layouts.get(station_id)

    async def search(self, query: StationQuery) -> list[StationMatch]:
        """Stations whose key contains the query key."""
        return [
            StationMatch(station, None)
            for station in self.data.stations
            if query.key is not None and query.key in (station.search_key or "")
        ][: query.limit]

    async def get(self, station_id: str) -> Station | None:
        """The station with ``station_id``."""
        return next((s for s in self.data.stations if s.id == station_id), None)

    async def register(self, station_id: str | None) -> CoverageRegister | None:
        """Entries of one station or of all."""
        entries = tuple(e for e in self.data.coverage.entries if station_id in {None, e.station})
        return CoverageRegister(self.data.coverage.as_of, entries)

    async def attributions(self, source_ids: Iterable[str]) -> list[Attribution]:
        """Attributions of the sources."""
        sources = (self.data.registry.get(source_id) for source_id in sorted(set(source_ids)))
        return [
            Attribution(s.id, s.attribution, s.licence.name, s.licence.url)
            for s in sources
            if s is not None and s.attribution is not None
        ]

    async def display_policy(self) -> DisplayPolicy:
        """Sources whose authorization lets their values be shown."""
        return DisplayPolicy(
            frozenset(
                source.id
                for source in self.data.registry.sources
                if source.authorization in DISPLAYABLE_AUTHORIZATIONS
            )
        )

    async def list_types(self) -> list[UnitType]:
        """The rolling-stock catalogue."""
        return list(self.data.rolling_stock)

    async def get_type(self, type_id: str) -> UnitType | None:
        """One rolling-stock type."""
        return next((t for t in self.data.rolling_stock if t.id == type_id), None)

    async def timetables(self) -> list[Timetable]:
        """The one synthetic timetable."""
        return [TIMETABLE]

    async def scheduled_runs(self, number: str, service_date: date) -> list[ScheduledRun]:
        """The synthetic trips with ``number``, when the timetable covers the date."""
        if not TIMETABLE.covers(service_date):
            return []
        return [ScheduledRun(trip, TIMETABLE) for trip in self.trips if number in trip.numbers]

    async def departures(
        self,
        stop_ids: Collection[str],
        service_date: date,
        earliest: ServiceTime,
        latest: ServiceTime,
    ) -> list[ScheduledRun]:
        """The synthetic trips leaving one of ``stop_ids`` between the two times."""
        if not TIMETABLE.covers(service_date):
            return []
        return [
            ScheduledRun(trip, TIMETABLE)
            for trip in self.trips
            if any(
                stop.stop_id in stop_ids
                and stop.departure is not None
                and earliest <= stop.departure <= latest
                for stop in trip.stops
            )
        ]


@pytest.fixture(scope="module")
def memory() -> InMemory:
    return InMemory(read_reference_data(REPOSITORY_DATA))


NOW = datetime(2026, 11, 29, 12, tzinfo=UTC)


def _client(  # noqa: PLR0913 # Each part of the API under test can be replaced.
    repository: InMemory,
    inputs: StopInputRepository | None = None,
    live: LiveData | None = None,
    *,
    observations: MemoryObservationStore | None = None,
    now: datetime = NOW,
    settings: Settings | None = None,
) -> TestClient:
    """The API over ``repository``, with coach-position inputs, live data and observations.

    Neither inputs nor live feeds exist by default, observations go to an empty store, and reports
    arrive at ``now``.
    """
    live = live or LiveData((), clock=lambda: NOW)
    store = observations or MemoryObservationStore()
    timetable = TimetableQueries(repository, repository, live=live)
    services = Services(
        catalogue=Catalogue(repository, repository, repository),
        timetable=timetable,
        rolling_stock=RollingStockCatalogue(repository, repository),
        coach_positions=CoachPositionQueries(
            timetable, inputs or UncoveredStopInputs(), repository, lambda: NOW
        ),
        station_layouts=StationLayouts(repository, repository, repository),
        connections=ConnectionQueries(
            runs=timetable,
            timetables=repository,
            stations=repository,
            layouts=repository,
            sources=repository,
            live=live,
            speeds=WALKING_SPEEDS,
            clock=lambda: NOW,
        ),
        live=live,
        observations=Observations(
            store=store, runs=timetable, stations=repository, clock=lambda: now
        ),
        retention=ObservationRetention(store=store, clock=lambda: NOW),
    )
    return TestClient(create_app(settings or Settings(environment="test"), services=services))


@pytest.fixture
def api(memory: InMemory) -> TestClient:
    return _client(memory)


def _problem(response: Response, status: HTTPStatus) -> dict[str, object]:
    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"
    body: dict[str, object] = response.json()
    assert body["status"] == status.value
    assert body["title"] == status.phrase
    return body


def test_without_a_database_resources_are_unavailable(client: TestClient) -> None:
    for path in (
        "/api/v1/stations?q=rimini",
        "/api/v1/stations/rimini",
        "/api/v1/coverage",
        "/api/v1/train-runs?number=2612&service_date=2026-12-01",
        "/api/v1/rolling-stock",
        "/api/v1/rolling-stock/etr-610",
        "/api/v1/coach-positions?number=2612&service_date=2026-12-01&stop_id=S3",
        "/api/v1/stations/rimini/platforms",
        "/api/v1/stations/rimini/paths?from_track=1&to_track=3",
        "/api/v1/connections?number=3001&service_date=2026-12-01&station_id=rimini",
    ):
        response = client.get(path)
        body = _problem(response, HTTPStatus.SERVICE_UNAVAILABLE)
        assert body["detail"] == "no database is configured"
        assert response.headers["retry-after"] == "30"


def test_stations_are_found_by_name_with_their_attributions(api: TestClient) -> None:
    body = api.get("/api/v1/stations", params={"q": "  RIMI"}).json()

    assert [result["station"]["id"] for result in body["results"]] == ["rimini"]
    station = body["results"][0]["station"]
    assert station["identifiers"]["uic"]["provenance"]["validation"] == "conflicting"
    assert station["location"]["value"] == {"lat": 44.0639662, "lon": 12.5738207}
    assert [a["source"] for a in body["attributions"]] == ["openstreetmap"]


def test_values_of_sources_not_authorized_for_display_are_withheld(api: TestClient) -> None:
    searched = api.get("/api/v1/stations", params={"q": "rimini"}).json()["results"][0]["station"]
    detail = api.get("/api/v1/stations/rimini").json()

    for station in (searched, detail["station"]):
        rinf = station["identifiers"]["rinf"]
        assert rinf["value"] is None
        assert rinf["provenance"] is None
        assert "'era-rinf'" in rinf["unknown_reason"]
    assert [a["source"] for a in detail["attributions"]] == ["openstreetmap"]


@pytest.mark.parametrize(
    ("params", "detail"),
    [
        ({}, "search by name, by position, or both"),
        ({"lat": "44.06"}, "give both lat and lon, or neither"),
        ({"q": "r"}, "at least 2 letters or digits"),
        ({"q": "!!!"}, "at least 2 letters or digits"),
    ],
)
def test_unanswerable_searches_are_explained(
    api: TestClient, params: dict[str, str], detail: str
) -> None:
    body = _problem(api.get("/api/v1/stations", params=params), HTTPStatus.UNPROCESSABLE_CONTENT)

    assert detail in str(body["detail"])


@pytest.mark.parametrize(
    "params", [{"q": "x" * 101}, {"q": "rimini", "radius_m": "50001"}, {"q": "ri", "limit": "51"}]
)
def test_search_parameters_are_bounded(api: TestClient, params: dict[str, str]) -> None:
    assert (
        api.get("/api/v1/stations", params=params).status_code == HTTPStatus.UNPROCESSABLE_CONTENT
    )


def test_a_station_has_its_provenance(api: TestClient) -> None:
    body = api.get("/api/v1/stations/milano-centrale").json()

    assert body["station"]["name"]["value"] == "Milano Centrale"
    assert body["station"]["name"]["provenance"]["source"] == "openstreetmap"
    assert body["station"]["name"]["unknown_reason"] is None


def test_unknown_stations_are_problems(api: TestClient) -> None:
    body = _problem(api.get("/api/v1/stations/atlantis"), HTTPStatus.NOT_FOUND)

    assert body["detail"] == "station 'atlantis' not found"
    assert api.get("/api/v1/stations/Not-A-Slug").status_code == HTTPStatus.UNPROCESSABLE_CONTENT


def test_the_coverage_register_is_served_per_station(api: TestClient) -> None:
    everything = api.get("/api/v1/coverage").json()
    rimini = api.get("/api/v1/coverage", params={"station": "rimini"}).json()

    assert len(everything["entries"]) == 48
    assert {entry["dimension"] for entry in rimini["entries"]} == {
        "timetable",
        "realtime",
        "platform-assignment",
        "formation",
        "platform-geometry",
        "station-navigation",
    }
    statuses = {(entry["dimension"], entry["status"]) for entry in everything["entries"]}
    assert {status for _, status in statuses} == {"candidate", "integrated"}
    assert {dimension for dimension, status in statuses if status == "integrated"} == {
        "platform-geometry",
        "station-navigation",
    }
    _problem(api.get("/api/v1/coverage", params={"station": "atlantis"}), HTTPStatus.NOT_FOUND)


def test_train_runs_have_utc_instants_provenance_and_no_platform(api: TestClient) -> None:
    body = api.get(
        "/api/v1/train-runs", params={"number": "02612", "service_date": "2026-12-01"}
    ).json()

    assert body["number"] == "2612"
    (run,) = body["runs"]
    assert run["numbers"] == ["2612"]
    assert run["calls"][0]["departure"] == "2026-12-01T22:50:00Z"
    assert run["calls"][-1]["arrival"] == "2026-12-01T23:40:00Z"
    assert run["calls"][0]["platform"]["value"] is None
    assert "not covered" in run["calls"][0]["platform"]["unknown_reason"]
    assert run["provenance"]["status"] == "scheduled"
    assert run["provenance"]["valid_until"] == "2026-12-12T23:00:00Z"
    assert body["timetables"][0]["covers_service_date"] is True
    assert body["attributions"][0]["text"].startswith("Timetable data: Trenord")


def test_runs_of_sources_not_authorized_for_display_are_withheld(memory: InMemory) -> None:
    class Withheld(InMemory):
        async def display_policy(self) -> DisplayPolicy:
            """No source may be shown."""
            return DisplayPolicy(frozenset())

    client = _client(Withheld(memory.data))

    body = client.get(
        "/api/v1/train-runs", params={"number": "2612", "service_date": "2026-12-01"}
    ).json()

    assert body["runs"] == []
    assert body["timetables"] == []
    assert body["attributions"] == []


def test_dates_outside_the_timetables_are_reported_as_not_covered(api: TestClient) -> None:
    body = api.get(
        "/api/v1/train-runs", params={"number": "2612", "service_date": "2027-01-10"}
    ).json()

    assert body["runs"] == []
    assert body["timetables"][0]["covers_service_date"] is False
    assert body["attributions"] == []


@pytest.mark.parametrize("number", ["FR 9727", "12-34"])
def test_invalid_train_numbers_are_problems(api: TestClient, number: str) -> None:
    response = api.get(
        "/api/v1/train-runs", params={"number": number, "service_date": "2026-12-01"}
    )

    _problem(response, HTTPStatus.UNPROCESSABLE_CONTENT)


@pytest.mark.parametrize(
    ("radius_m", "limit", "detail"),
    [(0.0, 10, "radius"), (60_000.0, 10, "radius"), (1_000.0, 0, "limit"), (1_000.0, 51, "limit")],
)
def test_station_queries_are_bounded(radius_m: float, limit: int, detail: str) -> None:
    with pytest.raises(InvalidQueryError, match=detail):
        StationQuery(text="rimini", near=None, radius_m=radius_m, limit=limit)


@pytest.mark.anyio
async def test_a_missing_coverage_register_is_not_found(memory: InMemory) -> None:
    class Empty(InMemory):
        async def register(self, station_id: str | None) -> CoverageRegister | None:
            """No register was imported."""
            del station_id
            return None

    empty = Empty(memory.data)

    with pytest.raises(NotFoundError, match="coverage register"):
        await Catalogue(empty, empty, empty).coverage(None)


def test_an_unreachable_database_makes_resources_unavailable() -> None:
    settings = Settings(
        environment="test",
        database_url="postgresql+asyncpg://railspot@127.0.0.1:1/railspot",  # type: ignore[arg-type] # pydantic converts str to SecretStr.
    )

    with TestClient(create_app(settings)) as unreachable:
        responses = [
            unreachable.get(path)
            for path in (
                "/api/v1/stations?q=rimini",
                "/api/v1/stations/rimini",
                "/api/v1/coverage",
                "/api/v1/train-runs?number=2612&service_date=2026-12-01",
                "/api/v1/stations/rimini/platforms",
                "/api/v1/stations/rimini/paths?from_track=1&to_track=3",
            )
        ]

    for response in responses:
        assert _problem(response, HTTPStatus.SERVICE_UNAVAILABLE)["detail"] == (
            "the database is unavailable"
        )


def test_uncertainty_and_unknown_positions_are_rendered() -> None:
    base = Provenance(
        source="openstreetmap",
        retrieved_at=datetime(2026, 11, 28, tzinfo=UTC),
        status=Status.OBSERVED,
    )

    ranged = ProvenanceModel.of(replace(base, uncertainty=UncertaintyRange(-5, 5, Unit.METRE)))
    unknown = ProvenanceModel.of(replace(base, uncertainty=UnknownUncertainty()))

    assert ranged.uncertainty == UncertaintyModel(kind="range", lower=-5, upper=5, unit=Unit.METRE)
    assert unknown.uncertainty == UncertaintyModel(kind="unknown")
    assert SourcedPoint.of(Unknown("Not mapped.")) == SourcedPoint(
        value=None, unknown_reason="Not mapped."
    )


def test_the_rolling_stock_catalogue_states_what_is_known(api: TestClient) -> None:
    body = api.get("/api/v1/rolling-stock").json()
    etr610 = api.get("/api/v1/rolling-stock/etr-610").json()["type"]

    assert [t["id"] for t in body["types"]] == [
        "frecciarossa-1000",
        "etr-500",
        "etr-700",
        "etr-675",
        "etr-610",
        "caravaggio",
        "vivalto",
    ]
    assert etr610["length_m"]["value"] == 187.4
    assert etr610["length_m"]["provenance"]["validation"] == "corroborated"
    assert etr610["identifiers"]["wikidata"]["value"] == "Q1023756"
    for unit_type in body["types"]:
        assert unit_type["cars"]["value"] is None
        assert "door positions" in unit_type["cars"]["unknown_reason"]
        assert unit_type["car_count"]["value"] is None
    assert body["attributions"] == []


def test_unknown_rolling_stock_types_are_problems(api: TestClient) -> None:
    body = _problem(api.get("/api/v1/rolling-stock/hyperloop"), HTTPStatus.NOT_FOUND)

    assert body["detail"] == "rolling-stock type 'hyperloop' not found"


def test_known_geometry_is_rendered_car_by_car() -> None:
    door = DoorGeometry(12.5, 1.3, frozenset({Side.RIGHT, Side.LEFT}))
    geometry = UnitGeometry((CarGeometry(25.0, (door,)),))

    rendered = SourcedGeometry.of(Known(geometry, ProvenanceModelSource.WIKIDATA))

    assert rendered.value is not None
    assert rendered.value.cars[0].length_m == 25.0
    assert rendered.value.cars[0].doors[0].sides == [Side.LEFT, Side.RIGHT]
    assert SourcedCount.of(Known(2, ProvenanceModelSource.WIKIDATA)).value == 2


COACH_POSITIONS = "/api/v1/coach-positions"
AT_GAMMA = {"number": "2612", "service_date": "2026-12-01", "stop_id": "S3"}
PLACEMENT_FIXTURE = fixture("placements/synthetic-short-platform.json")
SYNTHETIC = "synthetic"
"""Source id of the synthetic inputs: shown by the tests' display policy, in no registry."""


def _synthetic(
    valid_from: datetime | None = None, valid_until: datetime | None = None
) -> Provenance:
    return Provenance(
        source=SYNTHETIC,
        retrieved_at=datetime(2026, 11, 29, tzinfo=UTC),
        status=Status.OBSERVED,
        valid_from=valid_from,
        valid_until=valid_until,
    )


def _fixture_interval(value: dict[str, float]) -> Interval:
    return Interval(value["start_m"], value["end_m"])


def _fixture_inputs(
    *,
    formation: Provenance | None = None,
    stops: Provenance | None = None,
    platform: Provenance | None = None,
) -> StopInputs:
    """The synthetic placement fixture as the inputs of a call, with the given provenances."""
    formations = synthetic_formations(
        fixture(f"placements/{PLACEMENT_FIXTURE['formation_fixture']}")
    )
    axis = PLACEMENT_FIXTURE["platform"]
    return StopInputs(
        formations=Known(
            (Alternative("coupled-pair", formations["coupled-pair"]),), formation or _synthetic()
        ),
        stopping_positions=Known(
            tuple(
                Alternative(
                    hypothesis["label"],
                    StoppingPosition(
                        _fixture_interval(hypothesis["front"]), Direction(hypothesis["direction"])
                    ),
                )
                for hypothesis in PLACEMENT_FIXTURE["hypotheses"]
            ),
            stops or _synthetic(),
        ),
        platform=Known(
            PlatformAxis(
                axis["length_m"],
                tuple(
                    Sector(sector["label"], _fixture_interval(sector["span"]))
                    for sector in axis["sectors"]
                ),
            ),
            platform or _synthetic(),
        ),
    )


class SyntheticSources(InMemory):
    """The registry's display policy, plus the synthetic source of the tests."""

    async def display_policy(self) -> DisplayPolicy:
        """Displayable sources and ``synthetic``."""
        policy = await super().display_policy()
        return DisplayPolicy(policy.displayable | {SYNTHETIC})


class FixedInputs:
    """The same inputs for every call."""

    def __init__(self, inputs: StopInputs) -> None:
        """Answer ``inputs``."""
        self.inputs = inputs

    async def stop_inputs(self, run: TrainRun, call: Call) -> StopInputs:  # noqa: ARG002 # Same answer for every call.
        """The fixed inputs."""
        return self.inputs


def test_coach_positions_are_unknown_while_no_input_is_covered(api: TestClient) -> None:
    body = api.get(COACH_POSITIONS, params=AT_GAMMA).json()

    assert (body["number"], body["stop_id"]) == ("2612", "S3")
    [result] = body["results"]
    assert result["run"]["numbers"] == ["2612"]
    assert "calls" not in result["run"]
    assert result["call"]["stop"] == {"id": "S3", "name": "Gamma", "location": None}
    positions = result["coach_positions"]
    assert positions["value"] is None
    assert positions["provenance"] is None
    reason = positions["unknown_reason"]
    assert reason.startswith("Coach positions need the formation, the stopping position")
    for missing in ("Formation is not", "Stopping positions are not", "Platform geometry is not"):
        assert missing in reason
    assert [a["source"] for a in body["attributions"]] == ["trenord-gtfs"]
    assert [t["covers_service_date"] for t in body["timetables"]] == [True]


def test_runs_that_do_not_call_at_the_stop_have_no_result(api: TestClient) -> None:
    body = api.get(COACH_POSITIONS, params={**AT_GAMMA, "stop_id": "S2"}).json()

    assert body["results"] == []
    assert [t["source"] for t in body["timetables"]] == ["trenord-gtfs"]


@pytest.mark.parametrize(
    "params",
    [
        {**AT_GAMMA, "number": "26 12"},
        {**AT_GAMMA, "stop_id": ""},
        {**AT_GAMMA, "stop_id": "S" * 65},
    ],
    ids=["invalid-number", "empty-stop", "long-stop"],
)
def test_coach_position_queries_are_validated(api: TestClient, params: dict[str, str]) -> None:
    assert api.get(COACH_POSITIONS, params=params).status_code == HTTPStatus.UNPROCESSABLE_CONTENT


def test_coach_positions_are_computed_from_synthetic_inputs(memory: InMemory) -> None:
    client = _client(SyntheticSources(memory.data), FixedInputs(_fixture_inputs()))

    body = client.get(COACH_POSITIONS, params=AT_GAMMA).json()

    positions = body["results"][0]["coach_positions"]
    provenance = positions["provenance"]
    assert provenance["source"] == "railspot-geometric-engine"
    assert provenance["status"] == "inferred"
    assert provenance["retrieved_at"] == "2026-11-29T12:00:00Z"
    assert provenance["note"] == (
        "Computed from the formation, stopping position and platform of synthetic."
    )
    placement = positions["value"]
    assert placement["platform"]["length_m"] == 85.0
    assert [h["label"] for h in placement["hypotheses"]] == [
        "coupled-pair; towards-increasing",
        "coupled-pair; towards-decreasing",
    ]
    lead = placement["hypotheses"][0]["cars"][0]
    assert lead["coach_number"] == "1"
    assert lead["possible"] == {"start_m": 64.0, "end_m": 88.0}
    assert lead["reach"] == "partly"
    assert lead["doors"][0]["sides"] == ["left", "right"]
    coach_two = placement["coaches"][1]
    assert coach_two["coach_number"] == "2"
    assert coach_two["certain"] == {"start_m": 43.0, "end_m": 46.0}
    assert placement["coaches"][0]["certain"] is None
    assert [a["source"] for a in body["attributions"]] == ["trenord-gtfs"]


def test_inputs_of_sources_not_authorized_for_display_are_withheld(memory: InMemory) -> None:
    rinf = replace(_synthetic(), source="era-rinf")
    client = _client(SyntheticSources(memory.data), FixedInputs(_fixture_inputs(platform=rinf)))

    positions = client.get(COACH_POSITIONS, params=AT_GAMMA).json()["results"][0]["coach_positions"]

    assert positions["value"] is None
    assert (
        "Withheld: RailSpot may not show data of source 'era-rinf'" in positions["unknown_reason"]
    )


def test_inputs_valid_at_different_times_give_no_positions(memory: InMemory) -> None:
    late = _synthetic(valid_from=datetime(2026, 12, 2, tzinfo=UTC))
    early = _synthetic(valid_until=datetime(2026, 12, 1, tzinfo=UTC))
    inputs = _fixture_inputs(formation=early, platform=late)
    client = _client(SyntheticSources(memory.data), FixedInputs(inputs))

    positions = client.get(COACH_POSITIONS, params=AT_GAMMA).json()["results"][0]["coach_positions"]

    assert positions == {"value": None, "provenance": None, "unknown_reason": NOT_VALID_TOGETHER}


def test_computed_positions_are_valid_while_every_input_is(memory: InMemory) -> None:
    start, end = datetime(2026, 11, 1, tzinfo=UTC), datetime(2026, 12, 13, tzinfo=UTC)
    inputs = _fixture_inputs(
        stops=_synthetic(valid_from=start), platform=_synthetic(valid_until=end)
    )
    client = _client(SyntheticSources(memory.data), FixedInputs(inputs))

    positions = client.get(COACH_POSITIONS, params=AT_GAMMA).json()["results"][0]["coach_positions"]

    assert positions["provenance"]["valid_from"] == "2026-11-01T00:00:00Z"
    assert positions["provenance"]["valid_until"] == "2026-12-13T00:00:00Z"


def test_known_alternatives_are_named_and_distinct() -> None:
    stop = StoppingPosition(Interval.point(10.0), Direction.INCREASING)
    with pytest.raises(DomainError, match="alternative label"):
        Alternative(" ", stop)
    with pytest.raises(DomainError, match="at least one alternative"):
        replace(_fixture_inputs(), stopping_positions=Known((), _synthetic()))
    with pytest.raises(DomainError, match="two stopping positions share a label"):
        replace(
            _fixture_inputs(),
            stopping_positions=Known(
                (Alternative("a", stop), Alternative("a", stop)), _synthetic()
            ),
        )


def _with_layout(memory: InMemory, directory: Path) -> InMemory:
    """A repository where Rimini has the layout of the synthetic station."""
    repository = InMemory(memory.data)
    repository.layouts["rimini"] = read_osm(
        write_station(directory), "rimini", ORIGIN, datetime(2026, 11, 29, 10, tzinfo=UTC)
    )
    return repository


def _with_detour(repository: InMemory) -> InMemory:
    """Track 9's platform lies 10 m south of the island, but the map reaches it 1 km away.

    The walk from track 1 is 1010 m to the far node and 1000 m back: 2010 m against a limit of
    3 x 10 + 400 = 430 m for platforms 10 m apart.
    """
    layout = repository.layouts["rimini"]
    near, far = PLANE.unproject(-150, -12), PLANE.unproject(-150, -1012)
    detour = (
        Arc(201, 9902, 1010.0, Movement.WALK, None),
        Arc(9902, 201, 1010.0, Movement.WALK, None),
        Arc(9902, 9901, 1000.0, Movement.WALK, None),
        Arc(9901, 9902, 1000.0, Movement.WALK, None),
    )
    repository.layouts["rimini"] = StationLayout(
        station=layout.station,
        edges=(
            *layout.edges,
            PlatformEdge(
                track="9",
                origin=EdgeOrigin.PLATFORM_LINE,
                axis=(near, PLANE.unproject(-50, -12)),
                length_m=100.0,
                platform_side=Unknown("Not mapped."),
                provenance=layout.provenance,
            ),
        ),
        graph=NavigationGraph(
            layout.graph.arcs + detour,
            lifts=layout.graph.lifts,
            unusable_lifts=layout.graph.unusable_lifts,
        ),
        positions={**layout.positions, 9901: near, 9902: far},
        platform_nodes={**layout.platform_nodes, "9": frozenset({9901})},
        provenance=layout.provenance,
    )
    return repository


def test_stations_without_an_imported_layout_say_so(api: TestClient) -> None:
    body = api.get("/api/v1/stations/rimini/platforms").json()

    assert body == {
        "station_id": "rimini",
        "platforms": {"value": None, "provenance": None, "unknown_reason": NO_LAYOUT.reason},
        "attributions": [],
    }
    path = api.get("/api/v1/stations/rimini/paths", params={"from_track": "1", "to_track": "3"})
    assert path.json()["path"]["unknown_reason"] == NO_LAYOUT.reason
    assert path.json()["check"] == {
        "value": None,
        "provenance": None,
        "unknown_reason": NO_LAYOUT.reason,
    }


def test_platform_edges_come_with_their_provenance(memory: InMemory, tmp_path: Path) -> None:
    body = _client(_with_layout(memory, tmp_path)).get("/api/v1/stations/rimini/platforms").json()

    platforms = body["platforms"]
    assert platforms["provenance"]["source"] == "openstreetmap"
    edges = {edge["track"]: edge for edge in platforms["value"]}
    assert sorted(edges) == ["1", "2", "3"]
    assert edges["1"]["origin"] == "platform-area"
    assert edges["1"]["platform_side"]["value"] == "left"
    assert edges["3"]["platform_side"]["value"] is None
    assert edges["3"]["provenance"]["evidence"] == "https://www.openstreetmap.org/way/3001"
    assert [a["source"] for a in body["attributions"]] == ["openstreetmap"]


def test_walks_between_platforms_follow_the_mapped_walkways(
    memory: InMemory, tmp_path: Path
) -> None:
    client = _client(_with_layout(memory, tmp_path))
    params = {"from_track": "1", "to_track": "3"}

    shortest = client.get("/api/v1/stations/rimini/paths", params=params).json()
    step_free = client.get(
        "/api/v1/stations/rimini/paths", params={**params, "step_free": "true"}
    ).json()

    walk = shortest["path"]["value"]
    assert abs(walk["length_m"] - SHORTEST_1_TO_3_M) < 1e-6
    assert (walk["stairs"], walk["escalators"]) == (2, 0)
    assert len(walk["points"]) == 4
    assert shortest["path"]["provenance"]["status"] == "inferred"
    assert "not checked on site" in shortest["path"]["provenance"]["note"]
    assert step_free["step_free"] is True
    assert abs(step_free["path"]["value"]["length_m"] - STEP_FREE_1_TO_3_M) < 1e-6
    assert step_free["path"]["value"]["lifts"] == 2
    assert [a["source"] for a in shortest["attributions"]] == ["openstreetmap"]
    steps = [
        (step["kind"], step["incline"], step["passage"], step["tracks"], round(step["length_m"], 3))
        for step in walk["steps"]
    ]
    assert steps == [
        ("stairs", "down", None, [], 8.0),
        ("walk", None, "underpass", [], 40.0),
        ("stairs", "up", None, [], 10.0),
    ]
    assert [step["kind"] for step in step_free["path"]["value"]["steps"]] == [
        "lift",
        "walk",
        "walk",
        "lift",
    ]
    # The island's outline comes within 28 m of the platform of track 3: 58 m is plausible.
    check = shortest["check"]
    assert check["value"] == {
        "length_m": pytest.approx(SHORTEST_1_TO_3_M),
        "distance_m": pytest.approx(28.0),
        "limit_m": pytest.approx(3 * 28.0 + 400.0),
        "plausible": True,
    }
    assert check["provenance"]["source"] == "openstreetmap"
    assert "(D-0084)" in check["provenance"]["note"]


def test_unwalkable_or_unknown_queries_are_explained(memory: InMemory, tmp_path: Path) -> None:
    repository = _with_layout(memory, tmp_path)
    layout = repository.layouts["rimini"]
    repository.layouts["rimini"] = StationLayout(
        station=layout.station,
        edges=layout.edges,
        graph=layout.graph,
        positions={**layout.positions, 701: GeoPoint(44.0, 12.01)},
        platform_nodes={**layout.platform_nodes, "9": frozenset({701})},
        provenance=layout.provenance,
    )
    client = _client(repository)

    unreachable = client.get(
        "/api/v1/stations/rimini/paths", params={"from_track": "1", "to_track": "9"}
    ).json()
    unknown_track = client.get(
        "/api/v1/stations/rimini/paths", params={"from_track": "1", "to_track": "77"}
    )
    unknown_station = client.get("/api/v1/stations/atlantis/platforms")

    assert unreachable["path"]["value"] is None
    assert unreachable["path"]["unknown_reason"] == (
        "The map connects no walkway between the platforms of tracks '1' and '9'."
    )
    assert unreachable["check"]["value"] is None
    assert unreachable["check"]["unknown_reason"] == unreachable["path"]["unknown_reason"]
    detail = _problem(unknown_track, HTTPStatus.UNPROCESSABLE_CONTENT)["detail"]
    assert detail == "track '77' has no platform reachable on foot in the map"
    _problem(unknown_station, HTTPStatus.NOT_FOUND)


def test_a_walk_the_map_makes_implausible_is_withheld(memory: InMemory, tmp_path: Path) -> None:
    client = _client(_with_detour(_with_layout(memory, tmp_path)))

    body = client.get("/api/v1/stations/rimini/paths", params={"from_track": "1", "to_track": "9"})

    path, check = body.json()["path"], body.json()["check"]
    assert path["value"] is None
    assert path["unknown_reason"] == (
        "The map gives a walk of 2010 m between platforms 10 m apart, longer than the 430 m a "
        "plausible walk may measure (3 times the distance plus 400 m): a connection is probably "
        "missing from the map."
    )
    assert check["value"] == {
        "length_m": 2010.0,
        "distance_m": pytest.approx(10.0),
        "limit_m": pytest.approx(430.0),
        "plausible": False,
    }
    assert check["provenance"]["status"] == "inferred"


def test_layouts_of_sources_not_authorized_for_display_are_withheld(
    memory: InMemory, tmp_path: Path
) -> None:
    class Withheld(InMemory):
        async def display_policy(self) -> DisplayPolicy:
            """No source may be shown."""
            return DisplayPolicy(frozenset())

    repository = Withheld(memory.data)
    repository.layouts = _with_layout(memory, tmp_path).layouts

    body = _client(repository).get("/api/v1/stations/rimini/platforms").json()

    assert body["platforms"]["value"] is None
    assert "Withheld" in body["platforms"]["unknown_reason"]


RICCIONE_STOP = GeoPoint(43.9989786, 12.6587388)
RIMINI_STOP = GeoPoint(44.0639662, 12.5738207)


def _trip(
    number: str, stops: list[tuple[str, str, GeoPoint, str | None, str | None]]
) -> ScheduledTrip:
    return ScheduledTrip(
        trip_id=f"{number}-2026",
        operator="Synthetic Rail",
        numbers=(number,),
        mode=Mode.RAIL,
        route="RE",
        headsign=stops[-1][1],
        stops=tuple(
            ScheduledStop(
                sequence=index,
                stop_id=stop_id,
                stop_name=name,
                location=location,
                arrival=None if arrival is None else ServiceTime.parse(arrival),
                departure=None if departure is None else ServiceTime.parse(departure),
            )
            for index, (stop_id, name, location, arrival, departure) in enumerate(stops, start=1)
        ),
    )


BOLOGNA_STOP = GeoPoint(44.5058779, 11.3433433)
CONNECTING_TRIPS = (
    _trip(
        "3001",
        [
            ("S10", "Riccione", RICCIONE_STOP, None, "10:00:00"),
            ("S20", "Rimini", RIMINI_STOP, "10:20:00", None),
        ],
    ),
    _trip(
        "3003",
        [
            ("S20", "Rimini", RIMINI_STOP, None, "10:24:00"),
            ("S30", "Bologna Centrale", BOLOGNA_STOP, "11:30:00", None),
        ],
    ),
    _trip(
        "3005",
        [
            ("S20", "Rimini", RIMINI_STOP, None, "10:50:00"),
            ("S30", "Bologna Centrale", BOLOGNA_STOP, "12:00:00", None),
        ],
    ),
    _trip(
        "3007",
        [
            ("S20", "Rimini", RIMINI_STOP, None, "11:40:00"),
            ("S30", "Bologna Centrale", BOLOGNA_STOP, "13:00:00", None),
        ],
    ),
    _trip(
        "3009",
        [
            ("S20", "Rimini", RIMINI_STOP, None, "10:20:30"),
            ("S30", "Bologna Centrale", BOLOGNA_STOP, "11:20:00", None),
        ],
    ),
)
CONNECTIONS = {"number": "3001", "service_date": "2026-12-01", "station_id": "rimini"}


def test_connections_are_assessed_on_schedule(memory: InMemory, tmp_path: Path) -> None:
    repository = InMemory(memory.data, CONNECTING_TRIPS)
    repository.layouts = _with_layout(memory, tmp_path).layouts

    body = _client(repository).get("/api/v1/connections", params=CONNECTIONS).json()

    assert body["notice"].startswith("On schedule only")
    assert body["walking_speeds"]["value"] == {"slow_m_s": 0.9144, "fast_m_s": 1.2192}
    assert body["walking_speeds"]["provenance"]["source"] == "fhwa-mutcd"
    [arrival] = body["arrivals"]
    assert arrival["call"]["stop"]["name"] == "Rimini"
    connections = arrival["connections"]
    assert [c["run"]["numbers"] for c in connections] == [["3009"], ["3003"], ["3005"]]
    assert [c["scheduled_window_s"] for c in connections] == [30.0, 240.0, 1800.0]
    states = [c["assessment"]["value"]["state"] for c in connections]
    assert states == ["depends", "depends", "fits"], "the far ends of the platforms may not fit"
    comfortable = connections[2]["assessment"]
    farthest = 2 * ISLAND_AXIS_M
    assert comfortable["value"]["distance"] == {"start_m": 0.0, "end_m": pytest.approx(farthest)}
    assert comfortable["value"]["walking_time"]["upper_s"] == pytest.approx(farthest / 0.9144)
    assert comfortable["value"]["platform_pairs"] == 9
    assert (
        comfortable["value"]["unconnected_pairs"],
        comfortable["value"]["implausible_pairs"],
    ) == (
        0,
        0,
    )
    assert comfortable["provenance"]["source"] == "railspot-geometric-engine"
    assert [a["source"] for a in body["attributions"]] == ["openstreetmap", "trenord-gtfs"]


def test_connections_leave_implausible_walks_out(memory: InMemory, tmp_path: Path) -> None:
    repository = InMemory(memory.data, CONNECTING_TRIPS)
    repository.layouts = _with_detour(_with_layout(memory, tmp_path)).layouts

    body = _client(repository).get("/api/v1/connections", params=CONNECTIONS).json()

    comfortable = body["arrivals"][0]["connections"][2]["assessment"]["value"]
    # Without the check the walk from track 1 to track 9 would stretch the bound to 2410 m.
    assert comfortable["distance"]["end_m"] == pytest.approx(2 * ISLAND_AXIS_M)
    assert comfortable["state"] == "depends", "six pairs of platforms have no plausible walk"
    assert comfortable["platform_pairs"] == 16
    assert (comfortable["unconnected_pairs"], comfortable["implausible_pairs"]) == (0, 6)


@pytest.mark.parametrize(
    ("without", "reason"),
    [
        (
            "edges",
            "The map gives no plausible walk between platforms of known length at this station.",
        ),
        ("platforms", "The map shows no platform reachable on foot at this station."),
    ],
)
def test_connections_without_walks_to_bound_have_no_assessment(
    memory: InMemory, tmp_path: Path, without: str, reason: str
) -> None:
    layout = _with_layout(memory, tmp_path).layouts["rimini"]
    repository = InMemory(memory.data, CONNECTING_TRIPS)
    repository.layouts["rimini"] = (
        replace(layout, edges=()) if without == "edges" else replace(layout, platform_nodes={})
    )

    body = _client(repository).get("/api/v1/connections", params=CONNECTIONS).json()

    assessment = body["arrivals"][0]["connections"][0]["assessment"]
    assert assessment["value"] is None
    assert assessment["unknown_reason"] == f"The walk cannot be assessed. {reason}"


def test_connections_without_a_layout_have_no_assessment(memory: InMemory) -> None:
    body = (
        _client(InMemory(memory.data, CONNECTING_TRIPS))
        .get("/api/v1/connections", params=CONNECTIONS)
        .json()
    )

    assessment = body["arrivals"][0]["connections"][0]["assessment"]
    assert assessment["value"] is None
    assert assessment["unknown_reason"].startswith("The walk cannot be assessed.")
    assert [a["source"] for a in body["attributions"]] == ["trenord-gtfs"]


def test_connection_queries_are_validated(memory: InMemory) -> None:
    client = _client(InMemory(memory.data, CONNECTING_TRIPS))

    unknown = client.get("/api/v1/connections", params={**CONNECTIONS, "station_id": "atlantis"})
    narrow = client.get("/api/v1/connections", params={**CONNECTIONS, "window_minutes": "0"})
    wrong = client.get("/api/v1/connections", params={**CONNECTIONS, "number": "30 01"})
    elsewhere = client.get(
        "/api/v1/connections", params={**CONNECTIONS, "station_id": "brescia"}
    ).json()

    _problem(unknown, HTTPStatus.NOT_FOUND)
    assert narrow.status_code == HTTPStatus.UNPROCESSABLE_CONTENT
    assert wrong.status_code == HTTPStatus.UNPROCESSABLE_CONTENT
    assert elsewhere["arrivals"] == []


LIVE = LiveFeedConfig(
    source="synthetic-live",
    timetable="trenord-gtfs",
    refresh_every=timedelta(seconds=30),
    freshness=FreshnessPolicy(current_for=timedelta(minutes=2), kept_for=timedelta(minutes=30)),
)
MEASURED = NOW - timedelta(seconds=30)
TRAIN_RUNS = {"number": "2612", "service_date": "2026-12-01"}


class Shown(InMemory):
    """The repositories, with the synthetic live source allowed for display."""

    cited: frozenset[str] = frozenset()

    async def display_policy(self) -> DisplayPolicy:
        """The registry's policy, and the synthetic live source."""
        policy = await super().display_policy()
        return DisplayPolicy(policy.displayable | {LIVE.source})

    async def attributions(self, source_ids: Iterable[str]) -> list[Attribution]:
        """The attributions due, remembering which sources were cited."""
        self.cited = frozenset(source_ids)
        return await super().attributions(self.cited)


def _update(
    *stops: StopUpdate, trip_id: str = "2612-2026", measured_at: datetime = MEASURED
) -> RunUpdate:
    return RunUpdate(
        trip_id=trip_id, service_date=date(2026, 12, 1), measured_at=measured_at, stops=stops
    )


DELAYED = LiveFeed(
    created_at=MEASURED,
    updates=(
        _update(
            StopUpdate(
                sequence=1, stop_id=None, kind=StopUpdateKind.TIMES, departure=StatedDelay(300)
            )
        ),
    ),
)


def _live(
    *outcomes: LiveFeed | Exception,
    registry: Registry | None = None,
    clock: Clock | None = None,
) -> LiveData:
    """Live data from one synthetic feed, polled once for each outcome."""
    moment = clock or Clock(NOW)
    poller = LiveFeedPoller(
        LIVE,
        Reader(*outcomes),
        registry or Registry(LIVE.source),
        clock=moment,
        sleep=never,
        random=lambda: 0.0,
    )
    for _ in outcomes:
        asyncio.run(poller.poll())
    return LiveData([poller], clock=moment)


def _live_run(client: TestClient) -> dict[str, object]:
    (run,) = client.get("/api/v1/train-runs", params=TRAIN_RUNS).json()["runs"]
    live: dict[str, object] = run["live"]
    return live


def test_without_live_feeds_runs_keep_their_schedule(api: TestClient) -> None:
    assert _live_run(api) == {
        "value": None,
        "provenance": None,
        "unknown_reason": "No live source is configured for timetable 'trenord-gtfs': "
        "times are scheduled.",
    }
    assert api.get("/api/v1/live-feeds").json() == {"feeds": []}


def test_runs_carry_fresh_live_times_with_their_source(memory: InMemory) -> None:
    repository = Shown(memory.data)
    client = _client(repository, live=_live(DELAYED))

    body = client.get("/api/v1/train-runs", params=TRAIN_RUNS).json()

    (run,) = body["runs"]
    assert run["calls"][0]["departure"] == "2026-12-01T22:50:00Z", "the schedule stays"
    assert run["live"]["value"] == {
        "freshness": "fresh",
        "age_s": 30,
        "cancelled": False,
        "calls": [
            {
                "sequence": 1,
                "state": "expected",
                "arrival": None,
                "departure": {"expected": "2026-12-01T22:55:00Z", "delay_s": 300, "stated": True},
            },
            {
                "sequence": 2,
                "state": "expected",
                "arrival": {"expected": "2026-12-01T23:45:00Z", "delay_s": 300, "stated": False},
                "departure": None,
            },
        ],
    }
    provenance = run["live"]["provenance"]
    assert (provenance["source"], provenance["status"]) == ("synthetic-live", "observed")
    assert provenance["observed_at"] == "2026-11-29T11:59:30Z"
    assert provenance["valid_until"] == "2026-11-29T12:01:30Z"
    assert provenance["retrieved_at"] == "2026-11-29T12:00:00Z"
    assert provenance["note"].startswith("Expected times published by the source")
    assert repository.cited == {"trenord-gtfs", "synthetic-live"}


def test_stale_live_data_are_shown_with_their_age(memory: InMemory) -> None:
    clock = Clock(NOW)
    live = _live(DELAYED, clock=clock)
    clock.now = NOW + timedelta(minutes=5)

    value = _live_run(_client(Shown(memory.data), live=live))["value"]

    assert isinstance(value, dict)
    assert (value["freshness"], value["age_s"]) == ("stale", 330)


def test_a_cancelled_run_is_reported_as_such(memory: InMemory) -> None:
    cancelled = LiveFeed(created_at=MEASURED, updates=(replace(_update(), cancelled=True),))

    value = _live_run(_client(Shown(memory.data), live=_live(cancelled)))["value"]

    assert value == {"freshness": "fresh", "age_s": 30, "cancelled": True, "calls": []}


@pytest.mark.parametrize(
    ("live", "reason"),
    [
        (_live, "'synthetic-live' has not been read yet. Times are scheduled."),
        (
            lambda: _live(DELAYED, registry=Registry(LIVE.source, enabled=False)),
            "'synthetic-live' is not enabled in the source registry.",
        ),
        (
            lambda: _live(DELAYED, registry=Registry(LIVE.source, readable=False)),
            "The source registry cannot be read",
        ),
        (
            lambda: _live(LiveSourceError(FailureKind.UNAVAILABLE, "status 503")),
            "has no valid data (last failure: unavailable)",
        ),
        (
            lambda: _live(LiveFeed(created_at=MEASURED, updates=(_update(trip_id="other"),))),
            (
                "no update for this run: times are scheduled, which does not mean that the run "
                "is on time"
            ),
        ),
        (
            lambda: _live(
                LiveFeed(
                    created_at=MEASURED,
                    updates=(
                        _update(StopUpdate(sequence=9, stop_id=None, kind=StopUpdateKind.SKIPPED)),
                    ),
                )
            ),
            "refused: trip '2612-2026' has no call with stop sequence 9",
        ),
        (
            lambda: _live(
                LiveFeed(
                    created_at=MEASURED, updates=(_update(measured_at=NOW - timedelta(hours=1)),)
                )
            ),
            "refused: it is older than RailSpot may keep data of 'synthetic-live'",
        ),
    ],
    ids=["waiting", "not-enabled", "registry", "failure", "no-update", "misfit", "expired"],
)
def test_runs_say_why_they_have_no_live_data(
    memory: InMemory, live: Callable[[], LiveData], reason: str
) -> None:
    unknown = _live_run(_client(Shown(memory.data), live=live()))

    assert unknown["value"] is None
    assert reason in str(unknown["unknown_reason"])


def test_live_data_of_sources_not_authorized_for_display_are_withheld(memory: InMemory) -> None:
    unknown = _live_run(_client(memory, live=_live(DELAYED)))

    assert str(unknown["unknown_reason"]).startswith("Withheld: RailSpot may not show data")


def test_live_feeds_report_their_state(memory: InMemory) -> None:
    client = _client(memory, live=_live(LiveSourceError(FailureKind.UNAVAILABLE, "x"), DELAYED))

    assert client.get("/api/v1/live-feeds").json() == {
        "feeds": [
            {
                "source": "synthetic-live",
                "timetable": "trenord-gtfs",
                "state": "available",
                "created_at": "2026-11-29T11:59:30Z",
                "retrieved_at": "2026-11-29T12:00:00Z",
                "freshness": "fresh",
                "age_s": 30,
                "updates": 1,
                "unused": 0,
                "rejected": 0,
                "last_attempt_at": "2026-11-29T12:00:00Z",
                "last_failure": None,
                "consecutive_failures": 0,
                "circuit": "closed",
            }
        ]
    }


def test_a_poller_that_stops_by_itself_is_logged(
    memory: InMemory, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.ERROR)
    poller = LiveFeedPoller(
        LIVE,
        Reader(RuntimeError("defect")),
        Registry(LIVE.source),
        clock=lambda: NOW,
        sleep=never,
        random=lambda: 0.0,
    )

    with _client(memory, live=LiveData([poller], clock=lambda: NOW)) as client:
        client.get("/health")

    assert [record.getMessage() for record in caplog.records] == ["Background job stopped"]


def test_a_train_run_answer_has_one_live_answer_per_run() -> None:
    with pytest.raises(DomainError, match="1 runs need as many live answers, got 0"):
        TrainRunAnswer(
            number="2612",
            service_date=date(2026, 12, 1),
            runs=(run_on(TRIP, date(2026, 12, 1), ROME, TIMETABLE.provenance()),),
            live=(),
            timetables=(TIMETABLE,),
            attributions=(),
        )


LIVE_CONNECTIONS = LiveFeed(
    created_at=MEASURED,
    updates=(
        _update(
            StopUpdate(
                sequence=2, stop_id=None, kind=StopUpdateKind.TIMES, arrival=StatedDelay(1_500)
            ),
            trip_id="3001-2026",
        ),
        _update(
            StopUpdate(
                sequence=1, stop_id=None, kind=StopUpdateKind.TIMES, departure=StatedDelay(420)
            ),
            trip_id="3003-2026",
        ),
        replace(_update(trip_id="3009-2026"), cancelled=True),
    ),
)
"""3001 arrives 25 minutes late at Rimini, 3003 leaves 7 minutes late, 3009 is cancelled."""


def test_connections_use_fresh_live_times(memory: InMemory, tmp_path: Path) -> None:
    repository = Shown(memory.data, CONNECTING_TRIPS)
    repository.layouts = _with_layout(memory, tmp_path).layouts
    client = _client(repository, live=_live(LIVE_CONNECTIONS))

    body = client.get("/api/v1/connections", params=CONNECTIONS).json()

    assert body["notice"].startswith("Expected times of fresh live data where shown")
    [arrival] = body["arrivals"]
    assert arrival["arrival"] == {"instant": "2026-12-01T09:45:00Z", "basis": "live"}
    assert arrival["live"]["value"]["call"]["arrival"]["delay_s"] == 1_500
    connections = arrival["connections"]
    assert [c["run"]["numbers"] for c in connections] == [["3003"], ["3009"], ["3005"], ["3007"]]
    assert [c["scheduled_window_s"] for c in connections] == [240.0, 30.0, 1800.0, 4800.0]
    assert [c["window_s"] for c in connections] == [-840.0, None, 300.0, 3300.0]
    assert [c["departure"]["basis"] for c in connections] == [
        "live",
        "live",
        "scheduled",
        "scheduled",
    ], "3005 has no live update and keeps its schedule; 3007 is reached only through the delay"
    late, cancelled, mixed, reached = connections
    assert late["assessment"]["value"]["state"] == "too-short", "the delay breaks it"
    assert late["assessment"]["provenance"]["note"].startswith("Computed by RailSpot from the")
    assert cancelled["departure"] == {"instant": None, "basis": "live"}
    assert cancelled["assessment"] == {
        "value": None,
        "provenance": None,
        "unknown_reason": "No connection: the live data cancel this run.",
    }
    assert mixed["live"]["unknown_reason"].startswith("The live data of 'synthetic-live' have no")
    assert mixed["assessment"]["value"]["state"] == "depends"
    assert mixed["assessment"]["provenance"]["note"].startswith("Computed by RailSpot from the")
    assert reached["assessment"]["value"]["state"] == "fits"
    assert "synthetic-live" in repository.cited


@pytest.mark.parametrize(
    "update",
    [
        replace(_update(trip_id="3001-2026"), cancelled=True),
        _update(
            StopUpdate(sequence=2, stop_id=None, kind=StopUpdateKind.SKIPPED), trip_id="3001-2026"
        ),
        _update(
            StopUpdate(sequence=1, stop_id=None, kind=StopUpdateKind.SKIPPED),
            trip_id="3003-2026",
        ),
    ],
    ids=["arrival-cancelled", "arrival-skipped", "departure-skipped"],
)
def test_calls_the_live_data_rule_out_have_no_connection(
    memory: InMemory, update: RunUpdate
) -> None:
    feed = LiveFeed(created_at=MEASURED, updates=(update,))
    client = _client(Shown(memory.data, CONNECTING_TRIPS), live=_live(feed))

    [arrival] = client.get("/api/v1/connections", params=CONNECTIONS).json()["arrivals"]

    if update.trip_id == "3001-2026":
        assert arrival["arrival"] == {"instant": None, "basis": "live"}
        assert arrival["connections"] == []
    else:
        skipped = next(c for c in arrival["connections"] if c["run"]["numbers"] == ["3003"])
        assert skipped["window_s"] is None
        assert skipped["assessment"]["unknown_reason"] == (
            "No connection: the live data say that the train will not stop here."
        )


def test_stale_live_data_leave_connections_on_schedule(memory: InMemory) -> None:
    clock = Clock(NOW)
    live = _live(LIVE_CONNECTIONS, clock=clock)
    clock.now = NOW + timedelta(minutes=5)
    client = _client(Shown(memory.data, CONNECTING_TRIPS), live=live)

    body = client.get("/api/v1/connections", params=CONNECTIONS).json()

    assert body["notice"].startswith("On schedule only")
    [arrival] = body["arrivals"]
    assert arrival["arrival"] == {"instant": "2026-12-01T09:20:00Z", "basis": "scheduled"}
    assert arrival["live"]["value"]["freshness"] == "stale"
    assert [c["window_s"] for c in arrival["connections"]] == [30.0, 240.0, 1800.0]


def test_departures_outside_both_windows_and_calls_without_live_times(memory: InMemory) -> None:
    loop = _trip(
        "3011",
        [
            ("S20", "Rimini", RIMINI_STOP, None, "10:30:00"),
            ("S10", "Riccione", RICCIONE_STOP, "10:45:00", "10:46:00"),
            ("S20", "Rimini", RIMINI_STOP, "11:05:00", None),
        ],
    )
    feed = LiveFeed(
        created_at=MEASURED,
        updates=(
            _update(
                StopUpdate(
                    sequence=2, stop_id=None, kind=StopUpdateKind.TIMES, arrival=StatedDelay(1_500)
                ),
                trip_id="3001-2026",
            ),
            replace(_update(trip_id="3007-2026"), cancelled=True),
            _update(
                StopUpdate(
                    sequence=2, stop_id=None, kind=StopUpdateKind.TIMES, arrival=StatedDelay(60)
                ),
                trip_id="3005-2026",
            ),
        ),
    )
    client = _client(Shown(memory.data, (*CONNECTING_TRIPS, loop)), live=_live(feed))

    [arrival] = client.get("/api/v1/connections", params=CONNECTIONS).json()["arrivals"]

    numbers = [c["run"]["numbers"][0] for c in arrival["connections"]]
    assert numbers == ["3009", "3003", "3011", "3005"], "3007 is cancelled and was not due anyway"
    assert [c["window_s"] for c in arrival["connections"]] == [-1470.0, -1260.0, -900.0, 300.0]
    no_time = arrival["connections"][3]
    assert no_time["live"]["value"]["call"]["state"] == "no-data"
    assert no_time["departure"] == {"instant": "2026-12-01T09:50:00Z", "basis": "scheduled"}


def test_expired_observations_are_deleted_when_the_api_starts(memory: InMemory) -> None:
    store = MemoryObservationStore()

    with _client(memory, observations=store) as client:
        client.get("/health")

    assert store.purges == [NOW]


def test_a_purge_without_database_is_logged_and_retried_later(
    memory: InMemory, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING)

    with _client(memory, observations=MemoryObservationStore(available=False)) as client:
        client.get("/health")

    assert "Expired observations not deleted: the database is unavailable" in caplog.messages


REPORT = {
    "kind": "platform",
    "station_id": "rimini",
    "train_number": "3001",
    "track": "3",
    "notice": NOTICE_VERSION,
    "confirmed": True,
}
ARRIVING = datetime(2026, 12, 1, 9, 30, tzinfo=UTC)
"""Ten minutes after the synthetic 3001 is due at Rimini (10:20 in Italy, 09:20 UTC)."""


def _reporting(
    memory: InMemory, store: MemoryObservationStore, now: datetime = ARRIVING, *extra: ScheduledTrip
) -> TestClient:
    return _client(InMemory(memory.data, (*CONNECTING_TRIPS, *extra)), observations=store, now=now)


def test_a_platform_report_is_kept_anonymously_for_twelve_months(memory: InMemory) -> None:
    store = MemoryObservationStore()

    response = _reporting(memory, store).post("/api/v1/observations", json=REPORT)

    assert response.status_code == HTTPStatus.CREATED
    body = response.json()
    assert body["kind"] == "platform"
    assert (body["station_id"], body["train_number"], body["track"]) == ("rimini", "3001", "3")
    assert body["service_date"] == "2026-12-01"
    assert (body["received_at"], body["kept_until"]) == (
        "2026-12-01T09:30:00Z",
        "2027-12-01T09:30:00Z",
    )
    (kept,) = store.reports
    assert (kept.run.trip_id, kept.run.timetable) == ("3001-2026", "trenord-gtfs")
    assert kept.notice == NOTICE_VERSION


@pytest.mark.parametrize(
    ("changes", "part", "coach"),
    [
        ({"part": "front", "sector": "c"}, "FrontOfTrain", None),
        ({"part": "coach", "coach": 7, "sector": "D"}, "NumberedCoach", 7),
    ],
    ids=["front", "coach"],
)
def test_a_coach_position_names_the_part_of_the_train_and_the_sector(
    memory: InMemory, changes: dict[str, object], part: str, coach: int | None
) -> None:
    store = MemoryObservationStore()
    report = REPORT | {"kind": "coach-position"} | changes

    response = _reporting(memory, store).post("/api/v1/observations", json=report)

    assert response.status_code == HTTPStatus.CREATED
    (kept,) = store.reports
    assert kept.position is not None
    assert type(kept.position.part).__name__ == part
    assert getattr(kept.position.part, "number", None) == coach
    assert kept.position.sector in {"C", "D"}


def test_a_report_after_midnight_belongs_to_the_service_date_before(memory: InMemory) -> None:
    late = _trip(
        "3021",
        [
            ("S10", "Riccione", RICCIONE_STOP, None, "24:10:00"),
            ("S20", "Rimini", RIMINI_STOP, "24:30:00", None),
        ],
    )
    store = MemoryObservationStore()
    client = _reporting(memory, store, datetime(2026, 11, 30, 23, 45, tzinfo=UTC), late)

    response = client.post("/api/v1/observations", json=REPORT | {"train_number": "3021"})

    assert response.json()["service_date"] == "2026-11-30", "00:45 in Italy on 1 December"


@pytest.mark.parametrize(
    ("now", "changes", "extra", "problem_type"),
    [
        (datetime(2026, 12, 1, 12, tzinfo=UTC), {}, (), "urn:railspot:problem:no-run-due"),
        (ARRIVING, {"train_number": "9999"}, (), "urn:railspot:problem:no-run-due"),
        (ARRIVING, {"notice": "2020-01-01"}, (), "urn:railspot:problem:outdated-notice"),
        (ARRIVING, {"track": "!"}, (), "about:blank"),
        (
            ARRIVING,
            {},
            (
                replace(
                    _trip(
                        "3001",
                        [
                            ("S10", "Riccione", RICCIONE_STOP, None, "10:05:00"),
                            ("S20", "Rimini", RIMINI_STOP, "10:25:00", None),
                        ],
                    ),
                    trip_id="3001-bis",
                ),
            ),
            "urn:railspot:problem:ambiguous-run",
        ),
    ],
    ids=["no-run-now", "no-such-train", "outdated-notice", "track", "ambiguous"],
)
def test_reports_that_cannot_be_kept_say_why(
    memory: InMemory,
    now: datetime,
    changes: dict[str, object],
    extra: tuple[ScheduledTrip, ...],
    problem_type: str,
) -> None:
    store = MemoryObservationStore()
    client = _reporting(memory, store, now, *extra)

    response = client.post("/api/v1/observations", json=REPORT | changes)

    assert _problem(response, HTTPStatus.UNPROCESSABLE_CONTENT)["type"] == problem_type
    assert store.reports == []


@pytest.mark.parametrize(
    "changes",
    [
        {"confirmed": False},
        {"part": "front", "sector": "C"},
        {"kind": "coach-position"},
        {"kind": "coach-position", "part": "coach", "sector": "C"},
        {"kind": "coach-position", "part": "front", "coach": 3, "sector": "C"},
        {"ip_address": "203.0.113.7"},
    ],
    ids=[
        "unconfirmed",
        "platform-with-position",
        "no-position",
        "no-coach",
        "front-coach",
        "extra",
    ],
)
def test_malformed_reports_are_refused(memory: InMemory, changes: dict[str, object]) -> None:
    response = _reporting(memory, MemoryObservationStore()).post(
        "/api/v1/observations", json=REPORT | changes
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_CONTENT


def test_reports_at_unknown_stations_or_without_the_store_fail(memory: InMemory) -> None:
    client = _reporting(memory, MemoryObservationStore(available=False))

    unknown = client.post("/api/v1/observations", json=REPORT | {"station_id": "atlantide"})
    unavailable = client.post("/api/v1/observations", json=REPORT)

    _problem(unknown, HTTPStatus.NOT_FOUND)
    _problem(unavailable, HTTPStatus.SERVICE_UNAVAILABLE)


def test_a_client_sending_too_many_requests_is_asked_to_wait(api: TestClient) -> None:
    # The limiter runs on the real clock: requests are sent until one is refused.
    responses = [api.get("/api/v1/live-feeds") for _ in range(2 * REQUEST_BURST)]
    statuses = [response.status_code for response in responses]

    refused = statuses.index(HTTPStatus.TOO_MANY_REQUESTS)
    assert refused >= REQUEST_BURST, "a burst is admitted"
    body = _problem(responses[refused], HTTPStatus.TOO_MANY_REQUESTS)
    assert body["type"] == "urn:railspot:problem:too-many-requests"
    assert responses[refused].headers["Retry-After"] == "1"
    assert api.get("/health").status_code == HTTPStatus.OK, "health checks are not limited"


def test_a_client_sending_too_many_reports_is_asked_to_wait(memory: InMemory) -> None:
    client = _reporting(memory, MemoryObservationStore())

    statuses = [client.post("/api/v1/observations", json=REPORT).status_code for _ in range(6)]
    refused = client.post("/api/v1/observations", json=REPORT)

    assert statuses == [HTTPStatus.CREATED] * 6
    body = _problem(refused, HTTPStatus.TOO_MANY_REQUESTS)
    assert body["type"] == "urn:railspot:problem:too-many-reports"
    assert 0 < int(refused.headers["Retry-After"]) <= 600


def test_behind_the_proxy_each_client_address_has_its_own_limit(memory: InMemory) -> None:
    settings = Settings(environment="test", client_address_header="X-Real-IP")
    client = _client(
        InMemory(memory.data, CONNECTING_TRIPS),
        observations=MemoryObservationStore(),
        now=ARRIVING,
        settings=settings,
    )

    first = [
        client.post("/api/v1/observations", json=REPORT, headers={"X-Real-IP": "203.0.113.7"})
        for _ in range(7)
    ]
    other = client.post("/api/v1/observations", json=REPORT, headers={"X-Real-IP": "198.51.100.4"})

    assert first[-1].status_code == HTTPStatus.TOO_MANY_REQUESTS
    assert other.status_code == HTTPStatus.CREATED

"""The /api/v1 resources over in-memory repositories (no database)."""

from dataclasses import replace
from datetime import UTC, date, datetime
from http import HTTPStatus
from pathlib import Path
from zoneinfo import ZoneInfo
lazy from collections.abc import Iterable

import pytest
from fastapi.testclient import TestClient
lazy from httpx2 import Response

from railspot_api.application.catalogue import Attribution, Catalogue, StationMatch, StationQuery
from railspot_api.application.display import DISPLAYABLE_AUTHORIZATIONS, DisplayPolicy
from railspot_api.application.errors import InvalidQueryError, NotFoundError
from railspot_api.application.rolling_stock import RollingStockCatalogue
from railspot_api.application.services import Services
from railspot_api.application.timetable import ScheduledRun, Timetable, TimetableQueries
from railspot_api.domain.coverage import CoverageRegister
from railspot_api.domain.geo import GeoPoint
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
from railspot_api.domain.timetable import Mode, ScheduledStop, ScheduledTrip
from railspot_api.http.schemas import (
    ProvenanceModel,
    SourcedCount,
    SourcedGeometry,
    SourcedPoint,
    UncertaintyModel,
)
from railspot_api.infrastructure.reference_files import ReferenceData, read_reference_data
from railspot_api.main import create_app
from railspot_api.settings import Settings
lazy from railspot_api.domain.stations import Station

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

    def __init__(self, data: ReferenceData) -> None:
        """Serve ``data``."""
        self.data = data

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
        """The synthetic trip, when it matches."""
        runs = number in TRIP.numbers and TIMETABLE.covers(service_date)
        return [ScheduledRun(TRIP, TIMETABLE)] if runs else []


@pytest.fixture(scope="module")
def memory() -> InMemory:
    return InMemory(read_reference_data(REPOSITORY_DATA))


@pytest.fixture
def api(memory: InMemory) -> TestClient:
    services = Services(
        catalogue=Catalogue(memory, memory, memory),
        timetable=TimetableQueries(memory, memory),
        rolling_stock=RollingStockCatalogue(memory, memory),
    )
    return TestClient(create_app(Settings(environment="test"), services=services))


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

    assert len(everything["entries"]) == 42
    assert {entry["dimension"] for entry in rimini["entries"]} == {
        "timetable",
        "realtime",
        "platform-assignment",
        "formation",
        "platform-geometry",
        "station-navigation",
    }
    assert {entry["status"] for entry in everything["entries"]} == {"candidate"}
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

    withheld = Withheld(memory.data)
    services = Services(
        catalogue=Catalogue(withheld, withheld, withheld),
        timetable=TimetableQueries(withheld, withheld),
        rolling_stock=RollingStockCatalogue(withheld, withheld),
    )
    client = TestClient(create_app(Settings(environment="test"), services=services))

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

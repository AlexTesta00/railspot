"""The /api/v1 resources over a real PostgreSQL/PostGIS database (skipped without one)."""

import asyncio
from datetime import UTC, datetime
from pathlib import Path
lazy from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient

from railspot_api.infrastructure.database import Database
from railspot_api.infrastructure.gtfs import read_gtfs
from railspot_api.infrastructure.reference_files import read_reference_data
from railspot_api.infrastructure.reference_store import ReferenceStore
from railspot_api.infrastructure.timetable_store import TimetableStore
from railspot_api.main import create_app
from railspot_api.settings import Settings

REPOSITORY_DATA = Path(__file__).resolve().parents[3] / "data"


async def _load(url: str, feed: Path) -> None:
    database = Database.connect(url, statement_timeout_ms=60_000)
    try:
        await ReferenceStore(database.engine).replace(read_reference_data(REPOSITORY_DATA))
        await TimetableStore(database.engine).replace(
            "trenord-gtfs",
            read_gtfs(feed, "trenord-gtfs"),
            datetime(2026, 11, 28, 21, 54, tzinfo=UTC),
        )
    finally:
        await database.dispose()


@pytest.fixture
def api(
    clean_database: str,
    write_gtfs: Callable[[dict[str, str | None]], Path],
    gtfs_base: dict[str, str | None],
) -> Iterator[TestClient]:
    asyncio.run(_load(clean_database, write_gtfs(gtfs_base)))
    settings = Settings(environment="test", database_url=clean_database)  # type: ignore[arg-type] # pydantic converts str to SecretStr.
    with TestClient(create_app(settings)) as client:
        yield client


def test_stations_are_searched_by_name_and_by_proximity(api: TestClient) -> None:
    by_name = api.get("/api/v1/stations", params={"q": "santa maria"}).json()
    nearby = api.get(
        "/api/v1/stations", params={"lat": "45.4859", "lon": "9.2043", "radius_m": "1000"}
    ).json()
    both = api.get(
        "/api/v1/stations", params={"q": "bologna", "lat": "45.4859", "lon": "9.2043"}
    ).json()

    assert [r["station"]["id"] for r in by_name["results"]] == ["firenze-santa-maria-novella"]
    assert by_name["results"][0]["distance_m"] is None
    assert [r["station"]["id"] for r in nearby["results"]] == ["milano-centrale"]
    assert nearby["results"][0]["distance_m"] < 50
    assert both["results"] == []


def test_wildcards_in_names_are_taken_literally(api: TestClient) -> None:
    assert api.get("/api/v1/stations", params={"q": "mi_ano"}).json()["results"] == []


def test_stations_and_coverage_come_from_the_database(api: TestClient) -> None:
    rimini = api.get("/api/v1/stations/rimini").json()["station"]
    coverage = api.get("/api/v1/coverage", params={"station": "milano-centrale"}).json()

    assert rimini["identifiers"]["uic"]["provenance"]["validation"] == "conflicting"
    assert rimini["identifiers"]["rinf"]["value"] is None
    assert "'era-rinf'" in rimini["identifiers"]["rinf"]["unknown_reason"]
    assert rimini["location"]["value"] == {"lat": 44.0639662, "lon": 12.5738207}
    realtime = next(e for e in coverage["entries"] if e["dimension"] == "realtime")
    assert realtime["sources"] == ["rfi-passenger-information-services", "trenord-e015"]
    assert api.get("/api/v1/stations/atlantis").status_code == 404


def test_train_runs_come_from_the_imported_timetable(api: TestClient) -> None:
    weekday = api.get(
        "/api/v1/train-runs", params={"number": "2612", "service_date": "2099-12-01"}
    ).json()
    saturday = api.get(
        "/api/v1/train-runs", params={"number": "2612", "service_date": "2099-12-05"}
    ).json()
    later = api.get(
        "/api/v1/train-runs", params={"number": "2612", "service_date": "2100-01-04"}
    ).json()

    (run,) = weekday["runs"]
    assert run["operator"] == "Synthetic Rail"
    assert [call["stop"]["id"] for call in run["calls"]] == ["S1", "S2", "S3"]
    assert run["calls"][0]["stop"]["location"] == {"lat": 45.4858786, "lon": 9.2042617}
    assert run["calls"][0]["departure"] == "2099-12-01T22:50:00Z"
    assert run["calls"][1]["arrival"] == "2099-12-01T23:10:00Z"
    assert run["provenance"]["source"] == "trenord-gtfs"
    assert weekday["attributions"][0]["source"] == "trenord-gtfs"
    assert saturday["runs"] == []
    assert saturday["timetables"][0]["covers_service_date"] is True
    assert later["timetables"][0]["covers_service_date"] is False


def test_the_rolling_stock_catalogue_comes_from_the_database(api: TestClient) -> None:
    catalogue = api.get("/api/v1/rolling-stock").json()
    etr610 = api.get("/api/v1/rolling-stock/etr-610").json()["type"]

    assert len(catalogue["types"]) == 7
    assert etr610["name"]["value"] == "elettrotreni Cisalpino ETR.610"
    assert etr610["length_m"]["value"] == 187.4
    assert etr610["cars"]["value"] is None
    assert api.get("/api/v1/rolling-stock/hyperloop").status_code == 404

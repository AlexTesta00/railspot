import json
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from railspot_api.main import API_VERSION, app_factory, create_app
from railspot_api.settings import Environment, Settings


@pytest.mark.parametrize("environment", ["development", "test", "staging"])
def test_documentation_is_served_outside_production(environment: Environment) -> None:
    client = TestClient(create_app(Settings(environment=environment)))

    assert client.get("/docs").status_code == HTTPStatus.OK
    assert client.get("/openapi.json").json()["info"]["version"] == API_VERSION


def test_documentation_is_not_served_in_production() -> None:
    client = TestClient(create_app(Settings(environment="production")))

    assert client.get("/docs").status_code == HTTPStatus.NOT_FOUND
    assert client.get("/openapi.json").status_code == HTTPStatus.NOT_FOUND


def test_operation_ids_are_the_endpoint_function_names(settings: Settings) -> None:
    document = create_app(settings).openapi()

    operation_ids = [
        operation["operationId"]
        for path_item in document["paths"].values()
        for operation in path_item.values()
    ]

    assert operation_ids == [
        "get_health",
        "get_readiness",
        "search_stations",
        "get_station",
        "get_coverage",
        "find_train_runs",
        "list_rolling_stock",
        "get_rolling_stock_type",
        "find_coach_positions",
        "get_station_platforms",
        "find_station_path",
        "find_connections",
        "list_live_feeds",
        "report_observation",
    ]


def test_every_resource_documents_its_limit_of_requests(settings: Settings) -> None:
    document = create_app(settings).openapi()

    limited = {
        path: str(HTTPStatus.TOO_MANY_REQUESTS.value) in operation["responses"]
        for path, path_item in document["paths"].items()
        for operation in path_item.values()
    }

    assert limited.pop("/health") is False, "health checks are not limited"
    assert limited.pop("/ready") is False
    assert all(limited.values())


@pytest.mark.usefixtures("restore_logging")
def test_app_factory_reads_settings_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAILSPOT_RELEASE_VERSION", "9.9.9")

    response = TestClient(app_factory()).get("/health")

    assert response.json()["version"] == "9.9.9"


@pytest.mark.usefixtures("restore_logging")
def test_app_factory_emits_a_structured_startup_record(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("RAILSPOT_ENVIRONMENT", "staging")
    monkeypatch.setenv("RAILSPOT_RELEASE_VERSION", "0.0.1")

    app_factory()

    record = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert record["message"] == "RailSpot API configured"
    assert record["environment"] == "staging"
    assert record["release_version"] == "0.0.1"


def test_configured_feeds_are_polled_in_the_background_and_stopped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without a database the registry cannot be read, so the feed is never fetched."""
    feed = {
        "source": "trenord-e015",
        "timetable": "trenord-gtfs",
        "format": "gtfs-realtime",
        "url": "https://feeds.example.test/trip-updates",
        "refresh_every_s": 30,
        "current_for_s": 120,
        "kept_for_s": 1_800,
    }
    monkeypatch.setenv("RAILSPOT_LIVE_FEEDS", json.dumps([feed]))

    with TestClient(create_app(Settings())) as client:
        (status,) = client.get("/api/v1/live-feeds").json()["feeds"]

    assert status["source"] == "trenord-e015"
    assert status["state"] in {"waiting", "registry-unavailable"}
    assert status["last_attempt_at"] is None, "no request was sent"

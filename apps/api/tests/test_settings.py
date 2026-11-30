import json

import pytest
from pydantic import ValidationError

from railspot_api.settings import Settings


def test_defaults_describe_a_local_development_process() -> None:
    settings = Settings()

    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.release_version == "unreleased"
    assert settings.api_docs_enabled


def test_values_are_read_from_prefixed_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RAILSPOT_ENVIRONMENT", "production")
    monkeypatch.setenv("RAILSPOT_LOG_LEVEL", "WARNING")
    monkeypatch.setenv("RAILSPOT_RELEASE_VERSION", "0.0.1")

    settings = Settings()

    assert settings.environment == "production"
    assert settings.log_level == "WARNING"
    assert settings.release_version == "0.0.1"
    assert not settings.api_docs_enabled


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("RAILSPOT_ENVIRONMENT", "prod"),
        ("RAILSPOT_LOG_LEVEL", "VERBOSE"),
        ("RAILSPOT_RELEASE_VERSION", ""),
        ("RAILSPOT_RELEASE_VERSION", "1.0.0\nforged log line"),
        ("RAILSPOT_RELEASE_VERSION", "<script>"),
    ],
)
def test_invalid_values_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
    variable: str,
    value: str,
) -> None:
    monkeypatch.setenv(variable, value)

    with pytest.raises(ValidationError):
        Settings()


def test_settings_are_immutable() -> None:
    settings = Settings()

    with pytest.raises(ValidationError):
        settings.environment = "production"  # type: ignore[misc]  # Verifies runtime immutability.


FEED = {
    "source": "synthetic-live",
    "timetable": "synthetic-timetable",
    "format": "gtfs-realtime",
    "url": "https://feeds.example.test/trip-updates",
    "refresh_every_s": 30,
    "current_for_s": 120,
    "kept_for_s": 1_800,
}


def test_no_live_feed_is_configured_by_default() -> None:
    assert Settings().live_feeds == ()


def test_live_feeds_are_read_as_a_json_list(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAILSPOT_LIVE_FEEDS", json.dumps([FEED]))

    (feed,) = Settings().live_feeds

    assert (feed.source, feed.timetable, feed.url) == (
        "synthetic-live",
        "synthetic-timetable",
        "https://feeds.example.test/trip-updates",
    )
    assert (feed.refresh_every_s, feed.current_for_s, feed.kept_for_s) == (30, 120, 1_800)


@pytest.mark.parametrize(
    "feeds",
    [
        [FEED | {"url": "http://feeds.example.test/trip-updates"}],
        [FEED | {"current_for_s": 3_600, "kept_for_s": 60}],
        [FEED | {"refresh_every_s": 1}],
        [FEED | {"format": "siri"}],
        [FEED | {"token": "secret"}],
        [FEED | {"source": "Not A Slug"}],
        [FEED, FEED | {"timetable": "other-timetable"}],
        [FEED, FEED | {"source": "other-live"}],
    ],
    ids=["http", "kept", "interval", "format", "extra", "slug", "source", "timetable"],
)
def test_invalid_live_feeds_are_rejected(
    monkeypatch: pytest.MonkeyPatch, feeds: list[dict[str, object]]
) -> None:
    monkeypatch.setenv("RAILSPOT_LIVE_FEEDS", json.dumps(feeds))

    with pytest.raises(ValidationError):
        Settings()


def test_the_client_address_header_is_a_header_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAILSPOT_CLIENT_ADDRESS_HEADER", "X-Real-IP")
    assert Settings().client_address_header == "X-Real-IP"

    monkeypatch.setenv("RAILSPOT_CLIENT_ADDRESS_HEADER", "X-Real-IP: forged")
    with pytest.raises(ValidationError):
        Settings()

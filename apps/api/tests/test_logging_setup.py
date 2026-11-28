import json
import logging

import pytest

from railspot_api.logging_setup import JsonFormatter, configure_logging


def _format(**attributes: object) -> dict[str, object]:
    record = logging.makeLogRecord({"name": "railspot.test", "levelname": "INFO", **attributes})
    line = JsonFormatter().format(record)
    assert "\n" not in line
    payload: dict[str, object] = json.loads(line)
    return payload


def test_records_are_rendered_as_json_with_a_utc_timestamp() -> None:
    payload = _format(msg="Train %s departs", args=("FR 8810",), created=0.0)

    assert payload == {
        "timestamp": "1970-01-01T00:00:00.000+00:00",
        "level": "INFO",
        "logger": "railspot.test",
        "message": "Train FR 8810 departs",
    }


def test_extra_fields_are_kept_and_uvicorn_colour_duplicates_dropped() -> None:
    payload = _format(msg="Platform changed", platform="16", color_message="\x1b[1mx\x1b[0m")

    assert payload["platform"] == "16"
    assert "color_message" not in payload


def test_non_serialisable_extra_values_are_stringified() -> None:
    payload = _format(msg="Observed", value=object)

    assert payload["value"] == str(object)


def test_exceptions_and_stacks_are_serialised() -> None:
    error = ValueError("boom")

    payload = _format(msg="Failed", exc_info=(ValueError, error, None), stack_info="Stack")

    assert str(payload["exception"]).endswith("ValueError: boom")
    assert payload["stack"] == "Stack"


@pytest.mark.usefixtures("restore_logging")
def test_configure_logging_routes_uvicorn_server_records_through_the_json_handler(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("WARNING")

    logging.getLogger("uvicorn.error").warning("Server shutting down")
    logging.getLogger("railspot").info("Below the configured threshold")

    lines = capsys.readouterr().out.splitlines()
    assert [json.loads(line)["message"] for line in lines] == ["Server shutting down"]


@pytest.mark.usefixtures("restore_logging")
def test_configure_logging_never_emits_access_records_with_client_addresses(
    capsys: pytest.CaptureFixture[str],
) -> None:
    access_logger = logging.getLogger("uvicorn.access")
    # Simulates uvicorn's own setup, which runs before the application factory.
    access_logger.addHandler(logging.StreamHandler())

    configure_logging("DEBUG")
    access_logger.info('%s - "%s %s HTTP/%s" %d', "203.0.113.7:51234", "GET", "/health", "1.1", 200)

    assert "203.0.113.7" not in capsys.readouterr().out
    assert not access_logger.handlers
    assert not access_logger.propagate

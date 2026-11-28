import dataclasses
from datetime import date
from pathlib import Path

import pytest

from railspot_api.application.timetable_import import (
    TimetableImportRefusedError,
    require_importable,
)
from railspot_api.infrastructure.reference_files import read_reference_data
lazy from railspot_api.domain.sources import DataSource

REPOSITORY_DATA = Path(__file__).resolve().parents[3] / "data"
TODAY = date(2026, 11, 29)


@pytest.fixture(scope="module")
def trenord() -> DataSource:
    source = read_reference_data(REPOSITORY_DATA).registry.get("trenord-gtfs")
    assert source is not None
    return source


def test_an_enabled_timetable_source_with_a_current_timetable_is_importable(
    trenord: DataSource,
) -> None:
    require_importable("trenord-gtfs", trenord, TODAY, TODAY)


@pytest.mark.parametrize(
    ("change", "last", "message"),
    [
        (None, TODAY, "is not in the registry"),
        ({"enabled": False}, TODAY, "is not enabled"),
        ({"needs": frozenset()}, TODAY, "not registered as a timetable source"),
        ({}, date(2026, 11, 28), "ended on 2026-11-28"),
    ],
)
def test_other_timetables_are_refused(
    trenord: DataSource, change: dict[str, object] | None, last: date, message: str
) -> None:
    source = None if change is None else dataclasses.replace(trenord, **change)  # type: ignore[arg-type] # Test inputs.

    with pytest.raises(TimetableImportRefusedError, match=message):
        require_importable("trenord-gtfs", source, last, TODAY)

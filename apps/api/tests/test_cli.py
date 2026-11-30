from pathlib import Path
lazy from collections.abc import Callable

import pytest

from railspot_api.cli import main
from station_testing import write_station

REPOSITORY_DATA = Path(__file__).resolve().parents[3] / "data"


def test_a_database_url_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["migrate"]) == 2
    assert "RAILSPOT_DATABASE_URL is not set" in capsys.readouterr().err


def test_invalid_settings_are_reported(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("RAILSPOT_DATABASE_URL", "mysql://nope")

    assert main(["migrate"]) == 2
    assert "invalid configuration" in capsys.readouterr().err


def test_migrate_and_import_the_reference_data(
    clean_database: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("RAILSPOT_DATABASE_URL", clean_database)

    assert main(["migrate"]) == 0
    assert main(["import-reference", "--data-root", str(REPOSITORY_DATA)]) == 0
    assert (
        "imported 28 sources, 8 stations, 48 coverage entries and 7 rolling-stock types"
        in capsys.readouterr().out
    )


def test_invalid_reference_data_fails_the_import(
    clean_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("RAILSPOT_DATABASE_URL", clean_database)

    assert main(["import-reference", "--data-root", str(tmp_path)]) == 1
    assert "sources.json: cannot read the file" in capsys.readouterr().err


def test_an_unreachable_database_fails_cleanly(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(
        "RAILSPOT_DATABASE_URL", "postgresql+asyncpg://railspot@127.0.0.1:1/railspot"
    )

    assert main(["import-reference", "--data-root", str(REPOSITORY_DATA)]) == 1
    assert "database error" in capsys.readouterr().err


def test_import_a_timetable(
    clean_database: str,
    write_gtfs: Callable[[dict[str, str | None]], Path],
    gtfs_base: dict[str, str | None],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("RAILSPOT_DATABASE_URL", clean_database)
    feed = str(write_gtfs(gtfs_base))
    timetable = ["import-gtfs", "--retrieved-at", "2026-11-28T21:54:00Z", feed]
    assert main(["migrate"]) == 0
    assert main(["import-reference", "--data-root", str(REPOSITORY_DATA)]) == 0
    capsys.readouterr()

    assert main([timetable[0], "--source", "trenord-gtfs", *timetable[1:]]) == 0
    assert "imported 2 trips, 5 stop times" in (output := capsys.readouterr().out)
    assert "for 2099-11-30 to 2099-12-12, skipped 1 trips without a public number" in output

    assert main([timetable[0], "--source", "toscana-trenitalia-gtfs", *timetable[1:]]) == 1
    assert "'toscana-trenitalia-gtfs' is not enabled" in capsys.readouterr().err


def test_malformed_timetables_are_refused(
    clean_database: str,
    write_gtfs: Callable[[dict[str, str | None]], Path],
    gtfs_base: dict[str, str | None],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("RAILSPOT_DATABASE_URL", clean_database)
    feed = str(write_gtfs(gtfs_base | {"stops.txt": None}))

    arguments = [
        "import-gtfs",
        "--source",
        "trenord-gtfs",
        "--retrieved-at",
        "2026-11-28T21:54:00Z",
    ]
    assert main([*arguments, feed]) == 1
    assert "stops.txt: missing from the archive" in capsys.readouterr().err


@pytest.mark.parametrize(
    "retrieved_at", ["2026-11-28T21:54:00", "yesterday", "2999-01-01T00:00:00Z"]
)
def test_the_download_time_must_be_a_past_utc_instant(
    retrieved_at: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as raised:
        main(
            ["import-gtfs", "--source", "trenord-gtfs", "--retrieved-at", retrieved_at, "feed.zip"]
        )

    assert raised.value.code == 2
    assert "--retrieved-at" in capsys.readouterr().err


def test_import_the_openstreetmap_layout_of_a_station(
    clean_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("RAILSPOT_DATABASE_URL", clean_database)
    extract = write_station(tmp_path)
    assert main(["import-reference", "--data-root", str(REPOSITORY_DATA)]) == 0
    capsys.readouterr()

    arguments = ["import-osm", "--station", "riccione", "--retrieved-at", "2026-11-29T10:02:56Z"]
    assert main([*arguments, str(extract)]) == 0
    report = capsys.readouterr().out
    assert report.startswith("imported the OpenStreetMap layout of riccione: 3 platform edges")
    assert "(2 with the side of the track)" in report
    assert report.endswith("and 2 lifts\n")

    assert main(["map-gaps", "--station", "riccione"]) == 0
    gaps = capsys.readouterr().out
    assert gaps.startswith("# Gaps of the station maps\n")
    assert "| Riccione | 3 | 3 | 0 | 0 | 0 | 0 |" in gaps
    assert main(["map-gaps", "--station", "riccione", "--station", "rimini"]) == 1
    assert "station 'rimini' has no imported OpenStreetMap layout" in capsys.readouterr().err

    unknown = ["import-osm", "--station", "atlantis", "--retrieved-at", "2026-11-29T10:02:56Z"]
    assert main([*unknown, str(extract)]) == 1
    assert "station 'atlantis' is not in the catalogue" in capsys.readouterr().err
    assert main([*arguments, str(tmp_path / "missing.json")]) == 1
    assert "cannot read" in capsys.readouterr().err


def test_purge_the_expired_observations(
    clean_database: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("RAILSPOT_DATABASE_URL", clean_database)

    assert main(["migrate"]) == 0
    assert main(["purge-observations"]) == 0
    assert "deleted 0 expired passenger observations" in capsys.readouterr().out


def test_a_purge_without_database_fails_cleanly(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(
        "RAILSPOT_DATABASE_URL", "postgresql+asyncpg://railspot@127.0.0.1:1/railspot"
    )

    assert main(["purge-observations"]) == 1
    assert "the database is unavailable" in capsys.readouterr().err

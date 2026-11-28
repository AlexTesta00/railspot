from pathlib import Path

lazy import pytest

from railspot_api.cli import main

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
    assert "imported 25 sources, 7 stations and 42 coverage entries" in capsys.readouterr().out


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

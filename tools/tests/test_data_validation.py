import json
import shutil
from pathlib import Path

import pytest

from railspot_tools.data_validation import main, validate_repository

REPOSITORY_DATA = Path(__file__).resolve().parents[2] / "data"
STUDY = "docs/research/DATA_SOURCES.md"

PROVENANCE = {
    "source": "example-source",
    "retrieved_at": "2026-11-28T00:00:00Z",
    "status": "observed",
}
SOURCE = {
    "id": "example-source",
    "name": "Example source",
    "owner": "Example owner",
    "urls": ["https://example.org/data"],
    "access": "open-data-download",
    "formats": ["JSON"],
    "update_frequency": "unknown",
    "coverage": "unknown",
    "authentication": "none",
    "rate_limits": "unknown",
    "licence": {
        "name": "Creative Commons Attribution 4.0",
        "spdx": "CC-BY-4.0",
        "url": "https://creativecommons.org/licenses/by/4.0/",
    },
    "attribution": "Example owner, CC BY 4.0",
    "commercial_reuse": "allowed-with-conditions",
    "commercial_reuse_basis": "Attribution is required.",
    "retention": "unknown",
    "authorization": "not-required",
    "enabled": False,
    "needs": ["station-identity"],
    "study": f"{STUDY}#example-source",
    "open_questions": [],
}
STATION = {
    "id": "example-station",
    "pilot": False,
    "name": {"value": "Example", "provenance": PROVENANCE},
    "location": {"value": {"lat": 44.0, "lon": 12.6}, "provenance": PROVENANCE},
    "identifiers": {
        "osm": {"value": "node/1", "provenance": PROVENANCE},
        "uic": {"value": None, "unknown_reason": "No authorized source publishes it."},
        "rinf": {"value": None, "unknown_reason": "Not checked."},
    },
}


def _write(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")


def _messages(data_root: Path) -> list[str]:
    return [str(issue) for issue in validate_repository(data_root)]


def _write_study(data_root: Path, *headings: str) -> None:
    study = data_root.parent / STUDY
    study.parent.mkdir(parents=True, exist_ok=True)
    study.write_text("\n\n".join(["# Study", *headings]) + "\n", encoding="utf-8")


def _write_sources(data_root: Path, *sources: dict[str, object]) -> None:
    _write(
        data_root / "reference/sources.json",
        {
            "$schema": "../schemas/data-source.schema.json",
            "reviewed_on": "2026-11-28",
            "sources": list(sources),
        },
    )


@pytest.fixture
def data_root(tmp_path: Path) -> Path:
    """A data directory with the real schemas, minimal valid reference files and their study."""
    root = tmp_path / "data"
    shutil.copytree(REPOSITORY_DATA / "schemas", root / "schemas")
    _write_sources(root, SOURCE)
    _write_study(root, "### example-source")
    _write(
        root / "reference/stations.json",
        {"$schema": "../schemas/station.schema.json", "attribution": [], "stations": [STATION]},
    )
    return root


def _coverage(station: str) -> dict[str, object]:
    return {
        "$schema": "../schemas/coverage.schema.json",
        "as_of": "2026-11-28",
        "entries": [
            {
                "station": station,
                "dimension": "timetable",
                "status": "candidate",
                "sources": ["example-source"],
                "note": "Example entry.",
            },
        ],
    }


def test_repository_data_is_valid() -> None:
    assert validate_repository(REPOSITORY_DATA) == []


def test_minimal_reference_data_is_valid(data_root: Path) -> None:
    assert _messages(data_root) == []


def test_documents_must_declare_their_schema(data_root: Path) -> None:
    _write(data_root / "fixtures/undeclared.json", {"id": "x"})

    assert _messages(data_root) == [
        "fixtures/undeclared.json: missing `$schema` member with the path of its schema",
    ]


@pytest.mark.parametrize(
    "declared", ["../schemas/missing.schema.json", "../reference/sources.json"]
)
def test_schemas_must_exist_in_the_schema_directory(data_root: Path, declared: str) -> None:
    _write(data_root / "fixtures/odd.json", {"$schema": declared})

    assert _messages(data_root) == [f"fixtures/odd.json: unknown schema {declared!r}"]


def test_schema_violations_report_the_json_pointer(data_root: Path) -> None:
    station = json.loads(json.dumps(STATION))
    station["identifiers"]["uic"] = {"value": "12345", "provenance": PROVENANCE}
    _write(
        data_root / "reference/stations.json",
        {"$schema": "../schemas/station.schema.json", "attribution": [], "stations": [station]},
    )

    messages = _messages(data_root)

    assert messages
    assert all(
        message.startswith("reference/stations.json: /stations/0/identifiers/uic")
        for message in messages
    )


def test_conflicting_values_must_explain_the_conflict(data_root: Path) -> None:
    station = json.loads(json.dumps(STATION))
    station["identifiers"]["osm"]["provenance"] = PROVENANCE | {"validation": "conflicting"}
    _write(
        data_root / "reference/stations.json",
        {"$schema": "../schemas/station.schema.json", "attribution": [], "stations": [station]},
    )

    assert any("/stations/0/identifiers/osm" in message for message in _messages(data_root))


def test_values_without_provenance_are_rejected(data_root: Path) -> None:
    station = json.loads(json.dumps(STATION))
    station["name"] = {"value": "Example"}
    _write(
        data_root / "reference/stations.json",
        {"$schema": "../schemas/station.schema.json", "attribution": [], "stations": [station]},
    )

    assert any("/stations/0/name" in message for message in _messages(data_root))


def test_enabled_sources_must_be_authorized(data_root: Path) -> None:
    _write_sources(data_root, SOURCE | {"enabled": True, "authorization": "required-not-obtained"})

    assert any("/sources/0/authorization" in message for message in _messages(data_root))


def test_unknown_source_references_are_reported(data_root: Path) -> None:
    station = json.loads(json.dumps(STATION))
    station["name"]["provenance"]["source"] = "missing-source"
    _write(
        data_root / "reference/stations.json",
        {"$schema": "../schemas/station.schema.json", "attribution": [], "stations": [station]},
    )

    assert _messages(data_root) == [
        "reference/stations.json: unknown source 'missing-source' (not in reference/sources.json)",
    ]


def test_unknown_station_references_are_reported(data_root: Path) -> None:
    _write(data_root / "reference/coverage.json", _coverage("nowhere"))

    assert _messages(data_root) == [
        "reference/coverage.json: unknown station 'nowhere' (not in reference/stations.json)",
    ]


def test_references_without_reference_files_are_reported(data_root: Path) -> None:
    (data_root / "reference/sources.json").unlink()
    (data_root / "reference/stations.json").unlink()
    _write(data_root / "reference/coverage.json", _coverage("example-station"))

    unknown_station = "unknown station 'example-station' (not in reference/stations.json)"
    unknown_source = "unknown source 'example-source' (not in reference/sources.json)"

    assert _messages(data_root) == [
        f"reference/coverage.json: {unknown_station}",
        f"reference/coverage.json: {unknown_source}",
    ]


def test_duplicate_ids_are_reported(data_root: Path) -> None:
    _write_sources(data_root, SOURCE, SOURCE)

    assert _messages(data_root) == ["reference/sources.json: duplicate id 'example-source'"]


def test_duplicate_coverage_entries_are_reported(data_root: Path) -> None:
    coverage = _coverage("example-station")
    entries = coverage["entries"]
    assert isinstance(entries, list)
    coverage["entries"] = entries * 2
    _write(data_root / "reference/coverage.json", coverage)

    assert _messages(data_root) == [
        "reference/coverage.json: duplicate coverage entry for 'example-station' / 'timetable'",
    ]


def test_links_must_name_a_heading_of_the_document(data_root: Path) -> None:
    _write_study(data_root, "### another-source")

    assert _messages(data_root) == [
        f"reference/sources.json: study link '{STUDY}#example-source' matches no heading",
    ]


def test_links_to_missing_documents_are_reported(data_root: Path) -> None:
    (data_root.parent / STUDY).unlink()

    assert _messages(data_root) == [
        f"reference/sources.json: study link '{STUDY}#example-source' matches no heading",
    ]


@pytest.mark.parametrize(
    ("heading", "anchor"),
    [
        ("### example-source", "example-source"),
        ("## Method and limits ##", "method-and-limits"),
        (
            "## AS-001 — Riccione → Milano Centrale → Brescia, with a connection",
            "as-001--riccione--milano-centrale--brescia-with-a-connection",
        ),
    ],
)
def test_anchors_follow_github_rules(data_root: Path, heading: str, anchor: str) -> None:
    _write_sources(data_root, SOURCE | {"study": f"{STUDY}#{anchor}"})
    _write_study(data_root, "Text that is not a heading.", heading)

    assert _messages(data_root) == []


def test_invalid_schemas_stop_the_validation(data_root: Path) -> None:
    _write(data_root / "schemas/broken.schema.json", {"type": 5})
    _write(data_root / "schemas/misnamed.json", {"type": "object"})

    messages = _messages(data_root)

    assert messages[0].startswith("schemas/broken.schema.json: invalid schema:")
    assert messages[1] == "schemas/misnamed.json: schema files must end with .schema.json"


def test_unparsable_schemas_are_reported(data_root: Path) -> None:
    (data_root / "schemas/unparsable.schema.json").write_text("{", encoding="utf-8")

    assert _messages(data_root)[0].startswith("schemas/unparsable.schema.json: invalid JSON:")


def test_invalid_json_is_reported(data_root: Path) -> None:
    (data_root / "fixtures").mkdir()
    (data_root / "fixtures/broken.json").write_text("{", encoding="utf-8")

    assert _messages(data_root)[0].startswith("fixtures/broken.json: invalid JSON:")


def test_cli_reports_success_and_failure(
    data_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--data-root", str(data_root)]) == 0
    assert "2 data file(s) valid" in capsys.readouterr().out

    _write(data_root / "fixtures/undeclared.json", {})

    assert main(["--data-root", str(data_root)]) == 1
    assert "missing `$schema`" in capsys.readouterr().err

import json
import re
import shutil
from pathlib import Path

import pytest

from railspot_api.domain.provenance import Known, Validation
from railspot_api.infrastructure.reference_files import ReferenceDataError, read_reference_data

REPOSITORY_DATA = Path(__file__).resolve().parents[4] / "data"


@pytest.fixture
def data_root(tmp_path: Path) -> Path:
    root = tmp_path / "data"
    shutil.copytree(REPOSITORY_DATA / "reference", root / "reference")
    return root


def _edit(data_root: Path, name: str, change: object) -> None:
    path = data_root / "reference" / name
    document = json.loads(path.read_text(encoding="utf-8"))
    change(document)  # type: ignore[operator] # The callers pass callables.
    path.write_text(json.dumps(document), encoding="utf-8")


def test_the_repository_reference_data_is_read() -> None:
    data = read_reference_data(REPOSITORY_DATA)

    assert len(data.registry.sources) == 26
    assert len(data.stations) == 8
    assert len(data.coverage.entries) == 48
    assert len(data.rolling_stock) == 7
    rimini = next(station for station in data.stations if station.id == "rimini")
    assert isinstance(rimini.identifiers.uic, Known)
    assert rimini.identifiers.uic.provenance.validation is Validation.CONFLICTING
    assert [source.id for source in data.registry.sources if source.enabled] == [
        "trenord-gtfs",
        "openstreetmap",
    ]


@pytest.mark.parametrize(
    ("name", "change", "message"),
    [
        (
            "sources.json",
            lambda d: d["sources"][0].pop("owner"),
            "sources.json: /sources/0/owner: expected a string",
        ),
        (
            "sources.json",
            lambda d: d["sources"][0].update(access="telepathy"),
            "/sources/0/access: unknown value 'telepathy'",
        ),
        (
            "sources.json",
            lambda d: d["sources"][0].update(enabled=True),
            "/sources/0: source 'rfi-live-boards' cannot be enabled",
        ),
        (
            "sources.json",
            lambda d: d.update(reviewed_on="yesterday"),
            "/reviewed_on: invalid date 'yesterday'",
        ),
        (
            "sources.json",
            lambda d: d["sources"].append(d["sources"][0]),
            "duplicate source id 'rfi-live-boards'",
        ),
        (
            "stations.json",
            lambda d: d["stations"][0]["name"]["provenance"].update(source="nowhere"),
            "cites unknown sources ['nowhere']",
        ),
        (
            "stations.json",
            lambda d: d["stations"][0]["location"]["value"].update(lat=95),
            "/stations/0/location/value: latitude",
        ),
        (
            "stations.json",
            lambda d: d["stations"].append(d["stations"][0]),
            "duplicate station ids",
        ),
        (
            "coverage.json",
            lambda d: d["entries"][0].update(station="atlantis"),
            "unknown station 'atlantis'",
        ),
        (
            "coverage.json",
            lambda d: d["entries"][0].update(sources=["nowhere"]),
            "cites unknown sources ['nowhere']",
        ),
        (
            "coverage.json",
            lambda d: d["entries"].append(d["entries"][0]),
            "duplicate coverage entry",
        ),
        ("coverage.json", lambda d: d.pop("entries"), "coverage.json: /entries: expected an array"),
        (
            "rolling-stock.json",
            lambda d: d["types"][0]["car_count"].update(
                value=True, provenance=d["types"][0]["name"]["provenance"]
            ),
            "/types/0/car_count/value: expected an integer",
        ),
        (
            "rolling-stock.json",
            lambda d: d["types"][0]["length"].update(
                value="long", provenance=d["types"][0]["name"]["provenance"]
            ),
            "/types/0/length/value: expected a number",
        ),
        (
            "rolling-stock.json",
            lambda d: d["types"][0]["cars"].update(
                value={
                    "cars": [
                        {
                            "length_m": 20,
                            "doors": [{"offset_m": 30, "width_m": 1, "sides": ["left"]}],
                        }
                    ]
                },
                provenance=d["types"][0]["name"]["provenance"],
            ),
            "/types/0/cars/value/cars/0: the door at 30.0 m does not fit",
        ),
        (
            "rolling-stock.json",
            lambda d: d["types"][0]["cars"].update(
                value={
                    "cars": [
                        {"length_m": 20, "doors": [{"offset_m": 2, "width_m": 1, "sides": ["up"]}]}
                    ]
                },
                provenance=d["types"][0]["name"]["provenance"],
            ),
            "/types/0/cars/value/cars/0/doors/0/sides: unknown value 'up'",
        ),
        (
            "rolling-stock.json",
            lambda d: d["types"][0]["cars"].update(
                value={
                    "cars": [
                        {
                            "length_m": 20,
                            "doors": [{"offset_m": 2, "width_m": 0, "sides": ["left"]}],
                        }
                    ]
                },
                provenance=d["types"][0]["name"]["provenance"],
            ),
            "/types/0/cars/value/cars/0/doors/0: door width",
        ),
        (
            "rolling-stock.json",
            lambda d: d["types"][0]["cars"].update(
                value={"cars": []}, provenance=d["types"][0]["name"]["provenance"]
            ),
            "/types/0/cars/value: a unit has at least one car",
        ),
        (
            "rolling-stock.json",
            lambda d: d["types"].append(d["types"][0]),
            "duplicate rolling-stock type ids",
        ),
        (
            "rolling-stock.json",
            lambda d: d["types"][0]["name"]["provenance"].update(source="nowhere"),
            "rolling-stock type 'frecciarossa-1000' cites unknown sources ['nowhere']",
        ),
    ],
)
def test_problems_are_reported_with_their_location(
    data_root: Path, name: str, change: object, message: str
) -> None:
    _edit(data_root, name, change)

    with pytest.raises(ReferenceDataError, match=message.replace("[", r"\[").replace("]", r"\]")):
        read_reference_data(data_root)


def test_missing_and_malformed_files_are_reported(data_root: Path) -> None:
    (data_root / "reference/coverage.json").write_text("{", encoding="utf-8")
    with pytest.raises(
        ReferenceDataError, match=re.escape("coverage.json: invalid JSON at line 1")
    ):
        read_reference_data(data_root)

    (data_root / "reference/coverage.json").write_text("[]", encoding="utf-8")
    with pytest.raises(
        ReferenceDataError, match=re.escape("coverage.json: expected a JSON object")
    ):
        read_reference_data(data_root)

    (data_root / "reference/stations.json").unlink()
    with pytest.raises(ReferenceDataError, match=re.escape("stations.json: cannot read the file")):
        read_reference_data(data_root)

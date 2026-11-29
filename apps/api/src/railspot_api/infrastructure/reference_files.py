"""Read the reviewed reference data of ``data/reference/`` into domain objects.

The files are validated against their JSON Schemas in CI (``pnpm data:validate``); this reader
checks again everything the importer relies on, because the files it is given at run time may come
from elsewhere, and reports the file and the JSON pointer of every problem.
"""

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
lazy from collections.abc import Callable

from railspot_api.domain.coverage import CoverageEntry, CoverageRegister, CoverageStatus, Dimension
from railspot_api.domain.errors import DomainError
from railspot_api.domain.geo import GeoPoint
from railspot_api.domain.rolling_stock import UnitType
from railspot_api.domain.sources import (
    Access,
    Authorization,
    CommercialReuse,
    DataSource,
    Licence,
    Need,
    SourceRegistry,
)
from railspot_api.domain.stations import Station, StationIdentifiers
from railspot_api.infrastructure.json_codec import (
    JsonObject,
    JsonShapeError,
    geometry_from_json,
    optional_str,
    require_bool,
    require_list,
    require_number,
    require_object,
    require_str,
    require_str_list,
    sourced_from_json,
)

SOURCES_FILE = Path("reference/sources.json")
STATIONS_FILE = Path("reference/stations.json")
COVERAGE_FILE = Path("reference/coverage.json")
ROLLING_STOCK_FILE = Path("reference/rolling-stock.json")


class ReferenceDataError(ValueError):
    """A reference file cannot be read; the message names the file and the JSON pointer."""


@dataclass(frozen=True, slots=True)
class ReferenceData:
    """The reference files, consistent together: registry, stations, coverage, rolling stock."""

    registry: SourceRegistry
    stations: tuple[Station, ...]
    coverage: CoverageRegister
    rolling_stock: tuple[UnitType, ...]

    def __post_init__(self) -> None:
        """Every reference between the parts resolves."""
        source_ids = {source.id for source in self.registry.sources}
        station_ids = _check_cited(
            STATIONS_FILE, "station", [(s.id, s.sources()) for s in self.stations], source_ids
        )
        _check_cited(
            ROLLING_STOCK_FILE,
            "rolling-stock type",
            [(t.id, t.sources()) for t in self.rolling_stock],
            source_ids,
        )
        for entry in self.coverage.entries:
            if entry.station not in station_ids:
                message = f"{COVERAGE_FILE}: unknown station {entry.station!r}"
                raise ReferenceDataError(message)
            unknown = sorted(set(entry.sources) - source_ids)
            if unknown:
                message = (
                    f"{COVERAGE_FILE}: entry {entry.station!r} / {entry.dimension} "
                    f"cites unknown sources {unknown}"
                )
                raise ReferenceDataError(message)


def _check_cited(
    file: Path, kind: str, items: list[tuple[str, frozenset[str]]], source_ids: set[str]
) -> set[str]:
    """Check that ids are unique and every cited source is registered; return the ids."""
    ids = [identifier for identifier, _ in items]
    if len(set(ids)) != len(ids):
        message = f"{file}: duplicate {kind} ids"
        raise ReferenceDataError(message)
    for identifier, cited in items:
        unknown = sorted(cited - source_ids)
        if unknown:
            message = f"{file}: {kind} {identifier!r} cites unknown sources {unknown}"
            raise ReferenceDataError(message)
    return set(ids)


def _date(value: str, location: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise JsonShapeError(location=location, problem=f"invalid date {value!r}") from error


def _enum[E: (Access, Authorization, CommercialReuse, Need, Dimension, CoverageStatus)](
    kind: type[E], value: str, location: str
) -> E:
    try:
        return kind(value)
    except ValueError as error:
        raise JsonShapeError(location=location, problem=f"unknown value {value!r}") from error


def source_from_json(value: object, location: str) -> DataSource:
    """Parse one registry entry (also used for the entries stored in the database)."""
    document = require_object(value, location)
    licence = require_object(document.get("licence"), f"{location}/licence")
    return DataSource(
        id=require_str(document, "id", location),
        name=require_str(document, "name", location),
        owner=require_str(document, "owner", location),
        urls=require_str_list(document, "urls", location),
        access=_enum(Access, require_str(document, "access", location), f"{location}/access"),
        formats=require_str_list(document, "formats", location),
        update_frequency=require_str(document, "update_frequency", location),
        coverage=require_str(document, "coverage", location),
        authentication=require_str(document, "authentication", location),
        rate_limits=require_str(document, "rate_limits", location),
        licence=Licence(
            name=require_str(licence, "name", f"{location}/licence"),
            spdx=optional_str(licence, "spdx", f"{location}/licence"),
            url=optional_str(licence, "url", f"{location}/licence"),
        ),
        attribution=optional_str(document, "attribution", location),
        commercial_reuse=_enum(
            CommercialReuse,
            require_str(document, "commercial_reuse", location),
            f"{location}/commercial_reuse",
        ),
        commercial_reuse_basis=require_str(document, "commercial_reuse_basis", location),
        retention=require_str(document, "retention", location),
        authorization=_enum(
            Authorization,
            require_str(document, "authorization", location),
            f"{location}/authorization",
        ),
        enabled=require_bool(document, "enabled", location),
        needs=frozenset(
            _enum(Need, need, f"{location}/needs")
            for need in require_str_list(document, "needs", location)
        ),
        study=require_str(document, "study", location),
        open_questions=require_str_list(document, "open_questions", location),
    )


def _text(value: object, location: str) -> str:
    if not isinstance(value, str):
        raise JsonShapeError(location=location, problem="expected a string")
    return value


def _point(value: object, location: str) -> GeoPoint:
    document = require_object(value, location)
    lat, lon = require_number(document, "lat", location), require_number(document, "lon", location)
    try:
        return GeoPoint(lat=lat, lon=lon)
    except DomainError as error:
        raise JsonShapeError(location=location, problem=str(error)) from error


def _station(value: object, location: str) -> Station:
    document = require_object(value, location)
    identifiers = require_object(document.get("identifiers"), f"{location}/identifiers")
    where = f"{location}/identifiers"
    return Station(
        id=require_str(document, "id", location),
        pilot=require_bool(document, "pilot", location),
        name=sourced_from_json(document.get("name"), f"{location}/name", _text),
        location=sourced_from_json(document.get("location"), f"{location}/location", _point),
        identifiers=_identifiers(identifiers, where),
    )


def _identifiers(document: JsonObject, location: str) -> StationIdentifiers:
    try:
        return StationIdentifiers(
            osm=sourced_from_json(document.get("osm"), f"{location}/osm", _text),
            uic=sourced_from_json(document.get("uic"), f"{location}/uic", _text),
            rinf=sourced_from_json(document.get("rinf"), f"{location}/rinf", _text),
        )
    except DomainError as error:
        raise JsonShapeError(location=location, problem=str(error)) from error


def _count(value: object, location: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise JsonShapeError(location=location, problem="expected an integer")
    return value


def _length(value: object, location: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise JsonShapeError(location=location, problem="expected a number")
    return float(value)


def unit_type_from_json(value: object, location: str) -> UnitType:
    """Parse one rolling-stock type."""
    document = require_object(value, location)
    identifiers = require_object(document.get("identifiers"), f"{location}/identifiers")
    return UnitType(
        id=require_str(document, "id", location),
        name=sourced_from_json(document.get("name"), f"{location}/name", _text),
        length=sourced_from_json(document.get("length"), f"{location}/length", _length),
        car_count=sourced_from_json(document.get("car_count"), f"{location}/car_count", _count),
        cars=sourced_from_json(document.get("cars"), f"{location}/cars", geometry_from_json),
        wikidata=sourced_from_json(
            identifiers.get("wikidata"), f"{location}/identifiers/wikidata", _text
        ),
    )


def _coverage_entry(value: object, location: str) -> CoverageEntry:
    document = require_object(value, location)
    return CoverageEntry(
        station=require_str(document, "station", location),
        dimension=_enum(
            Dimension, require_str(document, "dimension", location), f"{location}/dimension"
        ),
        status=_enum(
            CoverageStatus, require_str(document, "status", location), f"{location}/status"
        ),
        sources=require_str_list(document, "sources", location),
        note=require_str(document, "note", location),
    )


def _load(data_root: Path, relative: Path) -> dict[str, object]:
    path = data_root / relative
    try:
        with path.open(encoding="utf-8") as handle:
            document = json.load(handle)
    except OSError as error:
        message = f"{relative}: cannot read the file: {error.strerror}"
        raise ReferenceDataError(message) from error
    except json.JSONDecodeError as error:
        message = f"{relative}: invalid JSON at line {error.lineno}: {error.msg}"
        raise ReferenceDataError(message) from error
    if not isinstance(document, dict):
        message = f"{relative}: expected a JSON object"
        raise ReferenceDataError(message)
    return document


def _items[T](
    data_root: Path, relative: Path, member: str, parse: Callable[[object, str], T]
) -> tuple[dict[str, object], tuple[T, ...]]:
    document = _load(data_root, relative)
    parsed: list[T] = []
    try:
        for index, item in enumerate(require_list(document, member, "")):
            location = f"/{member}/{index}"
            try:
                parsed.append(parse(item, location))
            except DomainError as error:
                raise JsonShapeError(location=location, problem=str(error)) from error
    except JsonShapeError as error:
        message = f"{relative}: {error}"
        raise ReferenceDataError(message) from error
    return document, tuple(parsed)


def read_reference_data(data_root: Path) -> ReferenceData:
    """Read and cross-check the reference files under ``data_root``.

    Raises:
        ReferenceDataError: if a file is missing or malformed, or the files disagree.
    """
    sources_document, sources = _items(data_root, SOURCES_FILE, "sources", source_from_json)
    _, stations = _items(data_root, STATIONS_FILE, "stations", _station)
    _, rolling_stock = _items(data_root, ROLLING_STOCK_FILE, "types", unit_type_from_json)
    coverage_document, entries = _items(data_root, COVERAGE_FILE, "entries", _coverage_entry)
    try:
        reviewed_on = _date(require_str(sources_document, "reviewed_on", ""), "/reviewed_on")
        registry = SourceRegistry(reviewed_on, sources)
    except (JsonShapeError, DomainError) as error:
        message = f"{SOURCES_FILE}: {error}"
        raise ReferenceDataError(message) from error
    try:
        as_of = _date(require_str(coverage_document, "as_of", ""), "/as_of")
        coverage = CoverageRegister(as_of, entries)
    except (JsonShapeError, DomainError) as error:
        message = f"{COVERAGE_FILE}: {error}"
        raise ReferenceDataError(message) from error
    return ReferenceData(registry, stations, coverage, rolling_stock)

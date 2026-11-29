"""JSON form of provenance and sourced values, shared by the data files and the database.

The shapes are those of ``data/schemas/provenance.schema.json``; instants are RFC 3339 strings in
UTC with a ``Z`` suffix.
"""

from datetime import UTC, datetime
lazy from collections.abc import Callable, Mapping

from railspot_api.domain.errors import DomainError
from railspot_api.domain.provenance import (
    Known,
    Provenance,
    Sourced,
    Status,
    Uncertainty,
    UncertaintyRange,
    Unit,
    Unknown,
    UnknownUncertainty,
    Validation,
)
from railspot_api.domain.rolling_stock import CarGeometry, DoorGeometry, Side, UnitGeometry

type JsonObject = Mapping[str, object]


class JsonShapeError(ValueError):
    """A JSON document does not have the expected shape; ``location`` is a JSON pointer."""

    def __init__(self, *, location: str, problem: str) -> None:
        """Record where the problem is and what it is."""
        super().__init__(f"{location or '/'}: {problem}")
        self.location = location
        self.problem = problem


def require_object(value: object, location: str) -> JsonObject:
    """Return ``value`` as a JSON object."""
    if not isinstance(value, dict):
        raise JsonShapeError(location=location, problem="expected an object")
    return value


def require_str(document: JsonObject, key: str, location: str) -> str:
    """Return the string member ``key``."""
    value = document.get(key)
    if not isinstance(value, str):
        raise JsonShapeError(location=f"{location}/{key}", problem="expected a string")
    return value


def optional_str(document: JsonObject, key: str, location: str) -> str | None:
    """Return the string member ``key``, or ``None`` when it is absent or null."""
    value = document.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise JsonShapeError(location=f"{location}/{key}", problem="expected a string or null")
    return value


def require_bool(document: JsonObject, key: str, location: str) -> bool:
    """Return the boolean member ``key``."""
    value = document.get(key)
    if not isinstance(value, bool):
        raise JsonShapeError(location=f"{location}/{key}", problem="expected a boolean")
    return value


def require_number(document: JsonObject, key: str, location: str) -> float:
    """Return the numeric member ``key`` (booleans are not numbers here)."""
    value = document.get(key)
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise JsonShapeError(location=f"{location}/{key}", problem="expected a number")
    return float(value)


def require_list(document: JsonObject, key: str, location: str) -> list[object]:
    """Return the array member ``key``."""
    value = document.get(key)
    if not isinstance(value, list):
        raise JsonShapeError(location=f"{location}/{key}", problem="expected an array")
    return value


def require_str_list(document: JsonObject, key: str, location: str) -> tuple[str, ...]:
    """Return the array of strings ``key``."""
    items = require_list(document, key, location)
    for index, item in enumerate(items):
        if not isinstance(item, str):
            raise JsonShapeError(location=f"{location}/{key}/{index}", problem="expected a string")
    return tuple(str(item) for item in items)


def _instant(text: str, location: str) -> datetime:
    if not text.endswith("Z"):
        raise JsonShapeError(location=location, problem="expected a UTC timestamp with a Z suffix")
    try:
        return datetime.fromisoformat(text)
    except ValueError as error:
        raise JsonShapeError(location=location, problem=f"invalid timestamp: {error}") from error


def _optional_instant(document: JsonObject, key: str, location: str) -> datetime | None:
    text = optional_str(document, key, location)
    return None if text is None else _instant(text, f"{location}/{key}")


def _uncertainty(document: JsonObject, location: str) -> Uncertainty:
    kind = require_str(document, "kind", location)
    if kind == "unknown":
        return UnknownUncertainty()
    if kind == "range":
        return UncertaintyRange(
            require_number(document, "lower", location),
            require_number(document, "upper", location),
            _enum(Unit, require_str(document, "unit", location), f"{location}/unit"),
        )
    raise JsonShapeError(location=f"{location}/kind", problem=f"unknown uncertainty kind {kind!r}")


def _enum[E: (Status, Validation, Unit, Side)](kind: type[E], value: str, location: str) -> E:
    try:
        return kind(value)
    except ValueError as error:
        raise JsonShapeError(location=location, problem=f"unknown value {value!r}") from error


def provenance_from_json(value: object, location: str) -> Provenance:
    """Parse a provenance object."""
    document = require_object(value, location)
    validation = optional_str(document, "validation", location)
    uncertainty = document.get("uncertainty")
    try:
        return Provenance(
            source=require_str(document, "source", location),
            retrieved_at=_instant(
                require_str(document, "retrieved_at", location), f"{location}/retrieved_at"
            ),
            status=_enum(Status, require_str(document, "status", location), f"{location}/status"),
            observed_at=_optional_instant(document, "observed_at", location),
            valid_from=_optional_instant(document, "valid_from", location),
            valid_until=_optional_instant(document, "valid_until", location),
            evidence=optional_str(document, "evidence", location),
            validation=None
            if validation is None
            else _enum(Validation, validation, f"{location}/validation"),
            uncertainty=None
            if uncertainty is None
            else _uncertainty(require_object(uncertainty, f"{location}/uncertainty"), location),
            note=optional_str(document, "note", location),
        )
    except DomainError as error:
        raise JsonShapeError(location=location, problem=str(error)) from error


def _utc_text(instant: datetime) -> str:
    return instant.astimezone(UTC).isoformat().replace("+00:00", "Z")


def provenance_to_json(provenance: Provenance) -> dict[str, object]:
    """Render a provenance object, omitting absent members."""
    document: dict[str, object] = {
        "source": provenance.source,
        "retrieved_at": _utc_text(provenance.retrieved_at),
        "status": provenance.status.value,
    }
    for name in ("observed_at", "valid_from", "valid_until"):
        instant: datetime | None = getattr(provenance, name)
        if instant is not None:
            document[name] = _utc_text(instant)
    if provenance.evidence is not None:
        document["evidence"] = provenance.evidence
    if provenance.validation is not None:
        document["validation"] = provenance.validation.value
    match provenance.uncertainty:
        case UncertaintyRange(lower=lower, upper=upper, unit=unit):
            document["uncertainty"] = {
                "kind": "range",
                "lower": lower,
                "upper": upper,
                "unit": unit.value,
            }
        case UnknownUncertainty():
            document["uncertainty"] = {"kind": "unknown"}
        case None:
            pass
    if provenance.note is not None:
        document["note"] = provenance.note
    return document


def sourced_from_json[T](
    value: object, location: str, parse_value: Callable[[object, str], T]
) -> Sourced[T]:
    """Parse a sourced value: ``{value, provenance}`` or ``{value: null, unknown_reason}``."""
    document = require_object(value, location)
    if document.get("value") is None:
        reason = require_str(document, "unknown_reason", location)
        try:
            return Unknown(reason)
        except DomainError as error:
            raise JsonShapeError(
                location=f"{location}/unknown_reason", problem=str(error)
            ) from error
    parsed = parse_value(document["value"], f"{location}/value")
    provenance = provenance_from_json(document.get("provenance"), f"{location}/provenance")
    return Known(parsed, provenance)


def geometry_from_json(value: object, location: str) -> UnitGeometry:
    """Parse the car-by-car geometry of a unit: ``{"cars": [{length_m, doors}, ...]}``."""
    document = require_object(value, location)
    cars: list[CarGeometry] = []
    for index, item in enumerate(require_list(document, "cars", location)):
        where = f"{location}/cars/{index}"
        car = require_object(item, where)
        doors: list[DoorGeometry] = []
        for position, door_item in enumerate(require_list(car, "doors", where)):
            door_where = f"{where}/doors/{position}"
            door = require_object(door_item, door_where)
            sides = frozenset(
                _enum(Side, side, f"{door_where}/sides")
                for side in require_str_list(door, "sides", door_where)
            )
            try:
                doors.append(
                    DoorGeometry(
                        require_number(door, "offset_m", door_where),
                        require_number(door, "width_m", door_where),
                        sides,
                    )
                )
            except DomainError as error:
                raise JsonShapeError(location=door_where, problem=str(error)) from error
        try:
            cars.append(CarGeometry(require_number(car, "length_m", where), tuple(doors)))
        except DomainError as error:
            raise JsonShapeError(location=where, problem=str(error)) from error
    try:
        return UnitGeometry(tuple(cars))
    except DomainError as error:
        raise JsonShapeError(location=location, problem=str(error)) from error


def geometry_to_json(geometry: UnitGeometry) -> dict[str, object]:
    """Render the car-by-car geometry of a unit."""
    return {
        "cars": [
            {
                "length_m": car.length_m,
                "doors": [
                    {
                        "offset_m": door.offset_m,
                        "width_m": door.width_m,
                        "sides": sorted(side.value for side in door.sides),
                    }
                    for door in car.doors
                ],
            }
            for car in geometry.cars
        ]
    }

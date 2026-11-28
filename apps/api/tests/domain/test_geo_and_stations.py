from datetime import UTC, datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.errors import DomainError
from railspot_api.domain.geo import GeoPoint
from railspot_api.domain.provenance import Known, Provenance, Status, Unknown
from railspot_api.domain.stations import Station, StationIdentifiers, search_key

PROVENANCE = Provenance(
    source="openstreetmap", retrieved_at=datetime(2026, 11, 28, tzinfo=UTC), status=Status.OBSERVED
)
RINF = Provenance(
    source="era-rinf", retrieved_at=datetime(2026, 11, 28, tzinfo=UTC), status=Status.OBSERVED
)


def _identifiers(**overrides: object) -> StationIdentifiers:
    fields: dict[str, object] = {
        "osm": Known("node/12294127310", PROVENANCE),
        "uic": Unknown("Not published by an authorized source."),
        "rinf": Known("IT05071", RINF),
    } | overrides
    return StationIdentifiers(**fields)  # type: ignore[arg-type] # Overrides are test inputs.


def _station(**overrides: object) -> Station:
    fields: dict[str, object] = {
        "id": "rimini",
        "pilot": True,
        "name": Known("Rimini", PROVENANCE),
        "location": Known(GeoPoint(44.0639662, 12.5738207), PROVENANCE),
        "identifiers": _identifiers(),
    } | overrides
    return Station(**fields)  # type: ignore[arg-type] # Overrides are test inputs.


def test_points_store_floats() -> None:
    point = GeoPoint(44, 12)

    assert (point.lat, point.lon) == (44.0, 12.0)
    assert isinstance(point.lat, float)


@pytest.mark.parametrize(
    ("lat", "lon"),
    [(90.5, 0), (-91, 0), (0, 180.1), (0, -181), (float("nan"), 0), (0, float("inf"))],
)
def test_points_reject_impossible_coordinates(lat: float, lon: float) -> None:
    with pytest.raises(DomainError, match="must be a finite number"):
        GeoPoint(lat, lon)


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Firenze Santa Maria Novella", "firenze santa maria novella"),
        ("Firenze S. M. Novella", "firenze s m novella"),
        ("  Città   di  Castello ", "citta di castello"),
        ("MILANO-CENTRALE", "milano centrale"),
        ("L'Aquila", "l aquila"),
    ],
)
def test_search_key_ignores_case_accents_and_punctuation(name: str, key: str) -> None:
    assert search_key(name) == key


@given(st.text())
def test_search_key_is_idempotent(text: str) -> None:
    assert search_key(search_key(text)) == search_key(text)


# Latin script only: Italian station names use it, and some Greek letters change length when
# upper-cased, so the property does not hold for every Unicode string.
@given(st.text(alphabet=st.characters(codec="latin-1", categories=["Lu", "Ll"]), min_size=1))
def test_search_key_ignores_case(text: str) -> None:
    assert search_key(text.upper()) == search_key(text.lower())


def test_station_exposes_its_search_key_and_sources() -> None:
    station = _station()

    assert station.search_key == "rimini"
    assert station.sources() == {"openstreetmap", "era-rinf"}
    assert _station(name=Unknown("Not mapped.")).search_key is None


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("osm", Known("12294127310", PROVENANCE), "OpenStreetMap element"),
        ("uic", Known("8413516", PROVENANCE), "UIC station code"),
        ("rinf", Known(" ", RINF), "RINF identifier"),
    ],
)
def test_identifiers_are_validated(field: str, value: Known[str], message: str) -> None:
    with pytest.raises(DomainError, match=message):
        _identifiers(**{field: value})


def test_station_ids_are_slugs_and_names_not_blank() -> None:
    with pytest.raises(DomainError, match="kebab-case"):
        _station(id="Rimini")
    with pytest.raises(DomainError, match="must not be empty"):
        _station(name=Known(" ", PROVENANCE))


def test_identifiers_may_be_unknown() -> None:
    identifiers = _identifiers(osm=Unknown("Not mapped."), rinf=Unknown("Not checked."))

    assert isinstance(identifiers.rinf, Unknown)

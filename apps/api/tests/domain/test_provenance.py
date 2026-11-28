from datetime import UTC, datetime, timedelta, timezone

import pytest

from railspot_api.domain.errors import DomainError
from railspot_api.domain.provenance import (
    Known,
    Provenance,
    Status,
    UncertaintyRange,
    Unit,
    Unknown,
    UnknownUncertainty,
    Validation,
    sources_of,
)

RETRIEVED = datetime(2026, 11, 28, 22, 6, 26, tzinfo=UTC)


def _provenance(**overrides: object) -> Provenance:
    fields: dict[str, object] = {
        "source": "openstreetmap",
        "retrieved_at": RETRIEVED,
        "status": Status.OBSERVED,
    } | overrides
    return Provenance(**fields)  # type: ignore[arg-type] # Overrides are test inputs, checked at run time.


def test_instants_are_normalised_to_utc() -> None:
    rome = timezone(timedelta(hours=1))
    provenance = _provenance(
        retrieved_at=datetime(2026, 11, 28, 23, 6, 26, tzinfo=rome),
        valid_from=datetime(2026, 12, 13, tzinfo=rome),
    )

    assert provenance.retrieved_at == RETRIEVED
    assert provenance.retrieved_at.tzinfo is UTC
    assert provenance.valid_from == datetime(2026, 12, 12, 23, tzinfo=UTC)


@pytest.mark.parametrize("field", ["retrieved_at", "observed_at", "valid_from", "valid_until"])
def test_naive_instants_are_rejected(field: str) -> None:
    with pytest.raises(DomainError, match="timezone-aware"):
        _provenance(**{field: datetime(2026, 11, 28)})  # noqa: DTZ001 # The naive value is the point.


def test_validity_period_must_not_be_empty() -> None:
    with pytest.raises(DomainError, match="earlier than valid_until"):
        _provenance(valid_from=RETRIEVED, valid_until=RETRIEVED)


@pytest.mark.parametrize("evidence", ["http://example.org", "https://", "https://a b"])
def test_evidence_must_be_an_https_url(evidence: str) -> None:
    with pytest.raises(DomainError, match="HTTPS URL"):
        _provenance(evidence=evidence)


def test_conflicting_values_need_a_note() -> None:
    with pytest.raises(DomainError, match="explains the conflict"):
        _provenance(validation=Validation.CONFLICTING)

    noted = _provenance(validation=Validation.CONFLICTING, note="RINF disagrees.")
    assert noted.note == "RINF disagrees."


def test_source_must_be_a_slug_and_notes_must_not_be_blank() -> None:
    with pytest.raises(DomainError, match="kebab-case"):
        _provenance(source="Open Street Map")
    with pytest.raises(DomainError, match="must not be empty"):
        _provenance(note="  ")


def test_validity_includes_its_start_and_excludes_its_end() -> None:
    start, end = RETRIEVED, RETRIEVED + timedelta(days=1)
    provenance = _provenance(valid_from=start, valid_until=end)

    assert provenance.is_valid_at(start)
    assert provenance.is_valid_at(end - timedelta(microseconds=1))
    assert not provenance.is_valid_at(end)
    assert not provenance.is_valid_at(start - timedelta(seconds=1))
    assert _provenance().is_valid_at(start)


def test_uncertainty_ranges_are_ordered_and_finite() -> None:
    assert UncertaintyRange(-2.5, 2.5, Unit.METRE).upper == 2.5
    with pytest.raises(DomainError, match="exceeds"):
        UncertaintyRange(3, 1, Unit.SECOND)
    with pytest.raises(DomainError, match="finite"):
        UncertaintyRange(float("nan"), 1, Unit.DEGREE)
    assert _provenance(uncertainty=UnknownUncertainty()).uncertainty == UnknownUncertainty()


def test_known_values_are_never_none_and_unknown_needs_a_reason() -> None:
    with pytest.raises(DomainError, match="cannot be None"):
        Known(None, _provenance())
    with pytest.raises(DomainError, match="must not be empty"):
        Unknown("")


def test_sources_of_lists_only_known_values() -> None:
    values = (
        Known("Rimini", _provenance()),
        Known("IT05071", _provenance(source="era-rinf")),
        Unknown("Not published."),
    )

    assert sources_of(*values) == {"openstreetmap", "era-rinf"}

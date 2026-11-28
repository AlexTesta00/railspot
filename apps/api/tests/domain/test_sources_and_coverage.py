from datetime import date

import pytest

from railspot_api.domain.coverage import CoverageEntry, CoverageRegister, CoverageStatus, Dimension
from railspot_api.domain.errors import DomainError
from railspot_api.domain.sources import (
    Access,
    Authorization,
    CommercialReuse,
    DataSource,
    Licence,
    Need,
    SourceRegistry,
)

CC_BY = Licence(
    "Creative Commons Attribution 4.0 International",
    "CC-BY-4.0",
    "https://creativecommons.org/licenses/by/4.0/",
)


def _source(**overrides: object) -> DataSource:
    fields: dict[str, object] = {
        "id": "trenord-gtfs",
        "name": "Trenord regional timetable",
        "owner": "Trenord S.r.l.",
        "urls": ("https://www.dati.lombardia.it/",),
        "access": Access.OPEN_DATA_DOWNLOAD,
        "formats": ("GTFS",),
        "update_frequency": "Unknown.",
        "coverage": "Lombardy.",
        "authentication": "None.",
        "rate_limits": "None published.",
        "licence": CC_BY,
        "attribution": "Trenord, CC BY 4.0",
        "commercial_reuse": CommercialReuse.ALLOWED_WITH_CONDITIONS,
        "commercial_reuse_basis": "Attribution required.",
        "retention": "No limit.",
        "authorization": Authorization.NOT_REQUIRED,
        "enabled": True,
        "needs": frozenset({Need.TIMETABLE}),
        "study": "docs/research/DATA_SOURCES.md#trenord-gtfs",
        "open_questions": (),
    } | overrides
    return DataSource(**fields)  # type: ignore[arg-type] # Overrides are test inputs.


def _entry(**overrides: object) -> CoverageEntry:
    fields: dict[str, object] = {
        "station": "milano-centrale",
        "dimension": Dimension.TIMETABLE,
        "status": CoverageStatus.CANDIDATE,
        "sources": ("trenord-gtfs",),
        "note": "Regional services only.",
    } | overrides
    return CoverageEntry(**fields)  # type: ignore[arg-type] # Overrides are test inputs.


@pytest.mark.parametrize(
    "authorization", [Authorization.REQUIRED_NOT_OBTAINED, Authorization.NOT_APPLICABLE]
)
def test_sources_cannot_be_enabled_without_an_authorization(authorization: Authorization) -> None:
    with pytest.raises(DomainError, match="cannot be enabled"):
        _source(authorization=authorization)

    assert not _source(authorization=authorization, enabled=False).enabled


def test_obtained_authorizations_allow_enabling() -> None:
    assert _source(authorization=Authorization.OBTAINED).enabled


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"id": "Trenord"}, "kebab-case"),
        ({"owner": ""}, "must not be empty"),
        ({"urls": ("http://insecure.example",)}, "HTTPS URL"),
        ({"attribution": " "}, "must not be empty"),
    ],
)
def test_source_fields_are_validated(overrides: dict[str, object], message: str) -> None:
    with pytest.raises(DomainError, match=message):
        _source(**overrides)


def test_licences_are_validated() -> None:
    with pytest.raises(DomainError, match="HTTPS URL"):
        Licence("CC BY", None, "http://creativecommons.org")
    with pytest.raises(DomainError, match="must not be empty"):
        Licence("", None, None)
    with pytest.raises(DomainError, match="must not be empty"):
        Licence("CC BY", "", None)


def test_registry_rejects_duplicates_and_finds_sources() -> None:
    registry = SourceRegistry(date(2026, 11, 28), (_source(),))

    assert registry.get("trenord-gtfs") == _source()
    assert registry.get("missing") is None
    with pytest.raises(DomainError, match="duplicate source id"):
        SourceRegistry(date(2026, 11, 28), (_source(), _source()))


def test_coverage_statuses_and_sources_agree() -> None:
    assert _entry(status=CoverageStatus.NONE, sources=()).sources == ()
    with pytest.raises(DomainError, match="requires no source"):
        _entry(status=CoverageStatus.NONE)
    with pytest.raises(DomainError, match="requires no source"):
        _entry(sources=())
    with pytest.raises(DomainError, match="repeats a source"):
        _entry(sources=("trenord-gtfs", "trenord-gtfs"))
    with pytest.raises(DomainError, match="kebab-case"):
        _entry(sources=("Trenord",))
    with pytest.raises(DomainError, match="must not be empty"):
        _entry(note="")


def test_coverage_register_has_one_entry_per_station_and_dimension() -> None:
    register = CoverageRegister(
        date(2026, 11, 28), (_entry(), _entry(dimension=Dimension.REALTIME))
    )

    assert len(register.entries) == 2
    with pytest.raises(DomainError, match="duplicate coverage entry"):
        CoverageRegister(date(2026, 11, 28), (_entry(), _entry()))


def test_licence_and_attribution_may_be_absent() -> None:
    internal = Licence("Internal", None, None)

    assert _source(licence=internal, attribution=None).attribution is None

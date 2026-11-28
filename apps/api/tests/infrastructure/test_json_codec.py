from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.provenance import (
    Known,
    Provenance,
    Status,
    UncertaintyRange,
    Unit,
    Unknown,
    UnknownUncertainty,
    Validation,
)
from railspot_api.infrastructure.json_codec import (
    JsonShapeError,
    provenance_from_json,
    provenance_to_json,
    sourced_from_json,
)

# Hypothesis takes naive bounds and attaches the time zone itself.
EARLIEST, LATEST = datetime(2000, 1, 1), datetime(2099, 12, 31)  # noqa: DTZ001
instants = st.datetimes(min_value=EARLIEST, max_value=LATEST, timezones=st.just(UTC))
texts = st.text(alphabet=st.characters(categories=["L", "N"]), min_size=1, max_size=20)


@st.composite
def provenances(draw: st.DrawFn) -> Provenance:
    validation = draw(st.none() | st.sampled_from(Validation))
    start = draw(st.none() | instants)
    length = timedelta(seconds=draw(st.integers(1, 10**8)))
    end = None if start is None else draw(st.none() | st.just(start + length))
    lower = draw(st.floats(-1e6, 1e6))
    return Provenance(
        source=draw(st.from_regex(r"[a-z0-9]+(-[a-z0-9]+)*", fullmatch=True)),
        retrieved_at=draw(instants),
        status=draw(st.sampled_from(Status)),
        observed_at=draw(st.none() | instants),
        valid_from=start,
        valid_until=end,
        evidence=draw(st.none() | st.just("https://example.org/evidence")),
        validation=validation,
        uncertainty=draw(
            st.none()
            | st.just(UnknownUncertainty())
            | st.builds(
                UncertaintyRange,
                st.just(lower),
                st.floats(lower, lower + 1e6),
                st.sampled_from(Unit),
            )
        ),
        note=draw(texts) if validation is Validation.CONFLICTING else draw(st.none() | texts),
    )


@given(provenances())
def test_provenance_survives_a_round_trip(provenance: Provenance) -> None:
    assert provenance_from_json(provenance_to_json(provenance), "") == provenance


def test_instants_are_written_in_utc_with_a_z_suffix() -> None:
    provenance = Provenance(
        source="trenord-gtfs",
        retrieved_at=datetime(2026, 11, 28, 22, 54, 1, tzinfo=UTC),
        status=Status.SCHEDULED,
    )

    assert provenance_to_json(provenance) == {
        "source": "trenord-gtfs",
        "retrieved_at": "2026-11-28T22:54:01Z",
        "status": "scheduled",
    }


@pytest.mark.parametrize(
    ("document", "location"),
    [
        ([], "/p"),
        (
            {"source": "x", "status": "observed", "retrieved_at": "2026-11-28T00:00:00+01:00"},
            "/p/retrieved_at",
        ),
        (
            {"source": "x", "status": "observed", "retrieved_at": "2026-13-28T00:00:00Z"},
            "/p/retrieved_at",
        ),
        ({"source": "x", "status": "guessed", "retrieved_at": "2026-11-28T00:00:00Z"}, "/p/status"),
        ({"source": 1, "status": "observed", "retrieved_at": "2026-11-28T00:00:00Z"}, "/p/source"),
        (
            {
                "source": "x",
                "status": "observed",
                "retrieved_at": "2026-11-28T00:00:00Z",
                "uncertainty": {"kind": "maybe"},
            },
            "/p/kind",
        ),
        (
            {
                "source": "x",
                "status": "observed",
                "retrieved_at": "2026-11-28T00:00:00Z",
                "validation": "conflicting",
            },
            "/p",
        ),
    ],
)
def test_malformed_provenance_is_located(document: object, location: str) -> None:
    with pytest.raises(JsonShapeError) as raised:
        provenance_from_json(document, "/p")

    assert raised.value.location == location


def _text(value: object, location: str) -> str:
    if not isinstance(value, str):
        raise JsonShapeError(location=location, problem="expected a string")
    return value


def test_sourced_values_are_known_or_unknown() -> None:
    known = {
        "value": "Rimini",
        "provenance": {
            "source": "openstreetmap",
            "retrieved_at": "2026-11-28T22:06:26Z",
            "status": "observed",
        },
    }

    assert isinstance(sourced_from_json(known, "/name", _text), Known)
    assert sourced_from_json(
        {"value": None, "unknown_reason": "Not mapped."}, "/name", _text
    ) == Unknown("Not mapped.")
    with pytest.raises(JsonShapeError, match="/name/unknown_reason"):
        sourced_from_json({"value": None, "unknown_reason": " "}, "/name", _text)
    with pytest.raises(JsonShapeError, match="/name/value"):
        sourced_from_json({"value": 3, "provenance": known["provenance"]}, "/name", _text)

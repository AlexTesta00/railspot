from datetime import UTC, date, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from gtfs_rt_testing import (
    CREATED,
    CREATED_AT,
    Event,
    StopTimeUpdate,
    TripUpdate,
    bytes_field,
    entity,
    feed,
    number_field,
    text_field,
    trip_updates,
)
from railspot_api.application.live import FailureKind, LiveSourceError
from railspot_api.domain.live import (
    LiveFeed,
    RunUpdate,
    StatedDelay,
    StatedInstant,
    StopUpdate,
    StopUpdateKind,
)
from railspot_api.infrastructure import gtfs_realtime
from railspot_api.infrastructure.gtfs_realtime import WireMessage, decode_feed

RECEIVED = CREATED_AT + timedelta(seconds=5)
SERVICE_DATE = date(2026, 12, 1)
EXPECTED_AT = int(datetime(2026, 12, 1, 8, 20, tzinfo=UTC).timestamp())


def _decode(payload: bytes) -> LiveFeed:
    return decode_feed(payload, received_at=RECEIVED)


def _failure(payload: bytes) -> LiveSourceError:
    with pytest.raises(LiveSourceError) as caught:
        _decode(payload)
    return caught.value


def test_the_encoding_matches_the_examples_of_the_guide() -> None:
    """Protocol Buffers encoding guide: 150 in field 1, "testing" in field 2, a negative int32."""
    assert number_field(1, 150) == bytes.fromhex("089601")
    assert text_field(2, "testing") == bytes.fromhex("120774657374696e67")
    assert number_field(1, -2) == bytes.fromhex("08feffffffffffffffff01"), "ten bytes"
    assert WireMessage(memoryview(bytes.fromhex("089601")), "Test1").number(1, "a") == 150
    test2 = WireMessage(memoryview(bytes.fromhex("120774657374696e67")), "Test2")
    assert test2.text(2, "b") == "testing"
    assert test2.number(3, "c") is None
    assert test2.text(4, "d") is None


def test_a_synthetic_feed_is_decoded() -> None:
    update = TripUpdate(
        stops=(
            StopTimeUpdate(sequence=2, arrival=Event(delay=120)),
            StopTimeUpdate(sequence=3, relationship=1, arrival=Event(delay=999)),
            StopTimeUpdate(stop_id="P4", departure=Event(time=EXPECTED_AT)),
            StopTimeUpdate(sequence=5, arrival=Event(delay=-30), departure=Event(delay=0)),
            StopTimeUpdate(sequence=6, relationship=2),
        ),
        timestamp=CREATED - 20,
    )

    decoded = _decode(trip_updates(update))

    assert decoded.created_at == CREATED_AT
    assert (decoded.unused, decoded.rejected) == (0, 0)
    assert decoded.update_of("SYN-1", SERVICE_DATE) == RunUpdate(
        trip_id="SYN-1",
        service_date=SERVICE_DATE,
        measured_at=CREATED_AT - timedelta(seconds=20),
        stops=(
            StopUpdate(
                sequence=2, stop_id=None, kind=StopUpdateKind.TIMES, arrival=StatedDelay(120)
            ),
            StopUpdate(sequence=3, stop_id=None, kind=StopUpdateKind.SKIPPED),
            StopUpdate(
                sequence=None,
                stop_id="P4",
                kind=StopUpdateKind.TIMES,
                departure=StatedInstant(datetime(2026, 12, 1, 8, 20, tzinfo=UTC)),
            ),
            StopUpdate(
                sequence=5,
                stop_id=None,
                kind=StopUpdateKind.TIMES,
                arrival=StatedDelay(-30),
                departure=StatedDelay(0),
            ),
            StopUpdate(sequence=6, stop_id=None, kind=StopUpdateKind.NO_DATA),
        ),
    )


def test_a_stated_time_wins_over_a_delay_and_measurement_defaults_to_creation() -> None:
    update = TripUpdate(stops=(StopTimeUpdate(sequence=1, departure=Event(60, EXPECTED_AT)),))

    decoded = _decode(trip_updates(update)).updates[0]

    assert decoded.measured_at == CREATED_AT
    assert decoded.stops[0].departure == StatedInstant(datetime(2026, 12, 1, 8, 20, tzinfo=UTC))


@pytest.mark.parametrize("relationship", [3, 7], ids=["cancelled", "deleted"])
def test_cancelled_and_deleted_trips_are_read_as_cancelled(relationship: int) -> None:
    update = TripUpdate(
        relationship=relationship, stops=(StopTimeUpdate(sequence=2, arrival=Event(delay=60)),)
    )

    decoded = _decode(trip_updates(update)).updates[0]

    assert decoded.cancelled
    assert decoded.stops == ()


def test_forms_railspot_does_not_apply_are_counted_as_unused() -> None:
    unused = [TripUpdate(trip_id=f"T{value}", relationship=value) for value in (1, 2, 5, 6, 8)]
    unnamed = [TripUpdate(trip_id=None), TripUpdate(start_date=None), TripUpdate(trip_id="")]
    deleted = entity("gone", TripUpdate(trip_id="GONE"), extra=number_field(2, 1))
    vehicle = entity("bus", extra=bytes_field(4, b""))
    extension = number_field(1000, 7)

    decoded = _decode(
        feed(
            *(entity(f"u{i}", update) for i, update in enumerate(unused + unnamed)),
            deleted,
            vehicle,
            entity("ok", TripUpdate(trip_id="OK", stops=())) + extension,
        )
    )

    assert decoded.unused == len(unused) + len(unnamed) + 1, "the vehicle entity is not counted"
    assert [update.trip_id for update in decoded.updates] == ["OK"]


@pytest.mark.parametrize(
    "update",
    [
        TripUpdate(trip_id="BAD", start_date="2026-12-01"),
        TripUpdate(trip_id="BAD", start_date="20261332"),
        TripUpdate(trip_id="BAD", stops=(StopTimeUpdate(sequence=1, arrival=Event(90_000)),)),
        TripUpdate(trip_id="BAD", stops=(StopTimeUpdate(sequence=1, arrival=Event(time=1 << 62)),)),
        TripUpdate(trip_id="BAD", timestamp=CREATED + 3_600),
        TripUpdate(trip_id="BAD", timestamp=1 << 62),
    ],
    ids=["date-format", "date", "delay", "time", "future", "timestamp"],
)
def test_implausible_trip_updates_are_refused_alone(update: TripUpdate) -> None:
    decoded = _decode(trip_updates(update, TripUpdate(trip_id="OK")))

    assert decoded.rejected == 1
    assert [update.trip_id for update in decoded.updates] == ["OK"]


@pytest.mark.parametrize(
    ("payload", "kind", "detail"),
    [
        (b"\x0a", FailureKind.INVALID_PAYLOAD, "ends inside a number"),
        (b"\x0a\x05\x0a", FailureKind.INVALID_PAYLOAD, "ends inside a field"),
        (b"\x08" + b"\xff" * 10 + b"\x01", FailureKind.INVALID_PAYLOAD, "longer than 10 bytes"),
        (b"\x08" + b"\xff" * 9 + b"\x7f", FailureKind.INVALID_PAYLOAD, "beyond 64 bits"),
        (b"\x00\x00", FailureKind.INVALID_PAYLOAD, "numbered 0"),
        (b"\x0b", FailureKind.INVALID_PAYLOAD, "wire type 3"),
        (number_field(1, 5), FailureKind.INVALID_PAYLOAD, "wrong wire type"),
        (number_field(9, 1) + text_field(9, "x"), FailureKind.INVALID_PAYLOAD, "two wire types"),
        (feed(version=None), FailureKind.INVALID_PAYLOAD, "no version"),
        (bytes_field(2, entity("e")), FailureKind.INVALID_PAYLOAD, "no header"),
        (feed() + bytes_field(1, b""), FailureKind.INVALID_PAYLOAD, "given 2 times"),
        (feed(bytes_field(3, b"")), FailureKind.INVALID_PAYLOAD, "no id"),
        (feed(text_field(1, "e") + bytes_field(3, b"")), FailureKind.INVALID_PAYLOAD, "no trip"),
        (
            feed(entity("e", TripUpdate(stops=(StopTimeUpdate(),)))),
            FailureKind.INVALID_PAYLOAD,
            "names no stop",
        ),
        (
            feed(entity("e", TripUpdate(stops=(StopTimeUpdate(sequence=1),)))),
            FailureKind.INVALID_PAYLOAD,
            "neither an arrival",
        ),
        (
            feed(entity("e", TripUpdate(stops=(StopTimeUpdate(sequence=1, arrival=Event()),)))),
            FailureKind.INVALID_PAYLOAD,
            "neither a time",
        ),
        (feed(bytes_field(1, b"\xff")), FailureKind.INVALID_PAYLOAD, "not UTF-8"),
        (feed(version="3.0"), FailureKind.OUT_OF_CONTRACT, "version '3.0'"),
        (feed(incrementality=1), FailureKind.OUT_OF_CONTRACT, "full datasets"),
        (feed(timestamp=None), FailureKind.OUT_OF_CONTRACT, "no creation time"),
        (feed(timestamp=CREATED + 3_600), FailureKind.OUT_OF_CONTRACT, "in the future"),
        (feed(timestamp=1 << 62), FailureKind.OUT_OF_CONTRACT, "not a representable time"),
        (trip_updates(TripUpdate(relationship=4)), FailureKind.OUT_OF_CONTRACT, "relationship 4"),
        (
            trip_updates(TripUpdate(stops=(StopTimeUpdate(sequence=1, relationship=3),))),
            FailureKind.OUT_OF_CONTRACT,
            "unscheduled stop",
        ),
        (
            trip_updates(TripUpdate(stops=(StopTimeUpdate(sequence=1, relationship=9),))),
            FailureKind.OUT_OF_CONTRACT,
            "relationship 9",
        ),
        (trip_updates(TripUpdate(), TripUpdate()), FailureKind.OUT_OF_CONTRACT, "twice"),
    ],
)
def test_malformed_and_unsupported_feeds_are_rejected_whole(
    payload: bytes, kind: FailureKind, detail: str
) -> None:
    failure = _failure(payload)

    assert failure.kind is kind
    assert detail in failure.detail


def test_feeds_larger_than_allowed_are_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gtfs_realtime, "MAX_FEED_BYTES", 8)

    assert _failure(feed()).kind is FailureKind.OUT_OF_CONTRACT


def test_fixed_width_fields_are_skipped_and_32_bit_fields_keep_their_low_bits() -> None:
    fixed = b"\x79" + bytes(8) + b"\x85\x01" + bytes(4)  # Field 15 (fixed64), field 16 (fixed32).
    stop = StopTimeUpdate(sequence=(1 << 32) + 2, arrival=Event(delay=(1 << 32) - 60))

    decoded = _decode(trip_updates(TripUpdate(stops=(stop,))) + fixed)

    assert decoded.updates[0].stops[0] == StopUpdate(
        sequence=2, stop_id=None, kind=StopUpdateKind.TIMES, arrival=StatedDelay(-60)
    )


def _decodes_or_fails_typed(payload: bytes) -> None:
    try:
        _decode(payload)
    except LiveSourceError as error:
        failure = error
    else:
        return
    assert failure.kind in {FailureKind.INVALID_PAYLOAD, FailureKind.OUT_OF_CONTRACT}


@given(st.binary(max_size=256))
def test_any_bytes_decode_or_fail_with_the_typed_error(payload: bytes) -> None:
    _decodes_or_fails_typed(payload)


VALID = trip_updates(
    TripUpdate(
        stops=(
            StopTimeUpdate(sequence=2, arrival=Event(delay=120)),
            StopTimeUpdate(stop_id="P4", departure=Event(time=EXPECTED_AT)),
        ),
        timestamp=CREATED,
    ),
    TripUpdate(trip_id="SYN-2", relationship=3),
)


@given(st.integers(0, len(VALID) - 1), st.integers(0, 255))
def test_damaged_feeds_decode_or_fail_with_the_typed_error(position: int, byte: int) -> None:
    damaged = VALID[:position] + bytes([byte]) + VALID[position + 1 :]
    _decodes_or_fails_typed(damaged)
    _decodes_or_fails_typed(VALID[:position])


@st.composite
def stop_time_updates(draw: st.DrawFn) -> tuple[StopTimeUpdate, StopUpdate]:
    """A stop time update and the stop update it must decode to."""
    sequence = draw(st.integers(0, 200))
    relationship = draw(st.sampled_from([None, 0, 1, 2]))
    if relationship in {1, 2}:
        kind = StopUpdateKind.SKIPPED if relationship == 1 else StopUpdateKind.NO_DATA
        return (
            StopTimeUpdate(sequence=sequence, relationship=relationship),
            StopUpdate(sequence=sequence, stop_id=None, kind=kind),
        )
    delays = st.one_of(st.none(), st.integers(-86_400, 86_400))
    arrival = draw(delays)
    departure = draw(st.integers(-86_400, 86_400) if arrival is None else delays)
    return (
        StopTimeUpdate(
            sequence=sequence,
            relationship=relationship,
            arrival=None if arrival is None else Event(delay=arrival),
            departure=None if departure is None else Event(delay=departure),
        ),
        StopUpdate(
            sequence=sequence,
            stop_id=None,
            kind=StopUpdateKind.TIMES,
            arrival=None if arrival is None else StatedDelay(arrival),
            departure=None if departure is None else StatedDelay(departure),
        ),
    )


@given(st.lists(stop_time_updates(), max_size=8), st.integers(0, 3_600))
def test_synthetic_trip_updates_survive_a_round_trip(
    stops: list[tuple[StopTimeUpdate, StopUpdate]], age: int
) -> None:
    update = TripUpdate(stops=tuple(stop for stop, _ in stops), timestamp=CREATED - age)

    decoded = _decode(trip_updates(update)).updates[0]

    assert decoded.stops == tuple(expected for _, expected in stops)
    assert decoded.measured_at == CREATED_AT - timedelta(seconds=age)

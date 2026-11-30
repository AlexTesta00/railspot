"""A minimal GTFS-Realtime encoder for synthetic feeds in the tests.

Feeds built here are synthetic: they describe no real train and are never served by the API.
Field numbers follow ``gtfs-realtime.proto``; the encoding follows the Protocol Buffers encoding
guide, and :mod:`test_gtfs_realtime` checks it against the guide's own examples.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

CREATED_AT = datetime(2026, 12, 1, 7, 30, tzinfo=UTC)
CREATED = int(CREATED_AT.timestamp())


def varint(value: int) -> bytes:
    """Base-128 encoding; a negative number as its 64-bit two's complement (ten bytes)."""
    remaining = value + (1 << 64) if value < 0 else value
    encoded = bytearray()
    while remaining > 0x7F:  # Seven bits per byte.
        encoded.append(remaining & 0x7F | 0x80)
        remaining >>= 7
    encoded.append(remaining)
    return bytes(encoded)


def number_field(number: int, value: int) -> bytes:
    """A varint field."""
    return varint(number << 3) + varint(value)


def bytes_field(number: int, payload: bytes) -> bytes:
    """A length-delimited field."""
    return varint(number << 3 | 2) + varint(len(payload)) + payload


def text_field(number: int, text: str) -> bytes:
    """A string field."""
    return bytes_field(number, text.encode())


@dataclass(frozen=True)
class Event:
    """A ``StopTimeEvent``."""

    delay: int | None = None
    time: int | None = None

    def encode(self) -> bytes:
        """The message body."""
        body = b"" if self.delay is None else number_field(1, self.delay)
        return body + (b"" if self.time is None else number_field(2, self.time))


@dataclass(frozen=True)
class StopTimeUpdate:
    """A ``TripUpdate.StopTimeUpdate``."""

    sequence: int | None = None
    stop_id: str | None = None
    arrival: Event | None = None
    departure: Event | None = None
    relationship: int | None = None

    def encode(self) -> bytes:
        """The message body."""
        parts = [
            b"" if self.sequence is None else number_field(1, self.sequence),
            b"" if self.arrival is None else bytes_field(2, self.arrival.encode()),
            b"" if self.departure is None else bytes_field(3, self.departure.encode()),
            b"" if self.stop_id is None else text_field(4, self.stop_id),
            b"" if self.relationship is None else number_field(5, self.relationship),
        ]
        return b"".join(parts)


@dataclass(frozen=True)
class TripUpdate:
    """A ``TripUpdate`` with its ``TripDescriptor``."""

    trip_id: str | None = "SYN-1"
    start_date: str | None = "20261201"
    relationship: int | None = None
    stops: tuple[StopTimeUpdate, ...] = ()
    timestamp: int | None = None

    def encode(self) -> bytes:
        """The message body."""
        trip = b"".join(
            [
                b"" if self.trip_id is None else text_field(1, self.trip_id),
                b"" if self.start_date is None else text_field(3, self.start_date),
                b"" if self.relationship is None else number_field(4, self.relationship),
            ]
        )
        body = bytes_field(1, trip) + b"".join(bytes_field(2, s.encode()) for s in self.stops)
        return body + (b"" if self.timestamp is None else number_field(4, self.timestamp))


def entity(identifier: str, trip_update: TripUpdate | None = None, *, extra: bytes = b"") -> bytes:
    """A ``FeedEntity`` body; ``extra`` holds other fields, such as a vehicle or a flag."""
    body = text_field(1, identifier)
    return body + (b"" if trip_update is None else bytes_field(3, trip_update.encode())) + extra


def feed(
    *entities: bytes,
    version: str | None = "2.0",
    timestamp: int | None = CREATED,
    incrementality: int | None = None,
) -> bytes:
    """A ``FeedMessage`` with a header and the given entity bodies."""
    header = b"".join(
        [
            b"" if version is None else text_field(1, version),
            b"" if incrementality is None else number_field(2, incrementality),
            b"" if timestamp is None else number_field(3, timestamp),
        ]
    )
    return bytes_field(1, header) + b"".join(bytes_field(2, body) for body in entities)


def trip_updates(*updates: TripUpdate) -> bytes:
    """A feed of the given trip updates, one entity each."""
    return feed(*(entity(f"e{index}", update) for index, update in enumerate(updates, start=1)))

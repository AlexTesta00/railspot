"""Decode GTFS-Realtime feeds into live updates of runs (trip updates only).

Format
    A feed is the Protocol Buffers (proto2) message ``FeedMessage`` of GTFS-Realtime. The field
    numbers below are those of the published ``gtfs-realtime.proto``
    (https://github.com/google/transit/blob/master/gtfs-realtime/proto/gtfs-realtime.proto, read
    on 2026-11-30); the wire format follows the Protocol Buffers encoding guide
    (https://protobuf.dev/programming-guides/encoding/). Only the fields RailSpot uses are read;
    other fields and extensions are skipped, as the format requires. Of two values of a singular
    number or string field the last one counts, and 32-bit fields keep the low 32 bits of the
    number, as the reference implementations do; a singular message given twice is refused,
    because merging messages is not supported.

What is read
    - The header: version ``2.0`` or ``1.0``, a full dataset, and the creation time, which is
      required because freshness is measured from it.
    - Trip updates of scheduled trips named by trip id and start date, cancelled or with stop time
      updates. A stated instant wins over a stated delay. A deleted trip is read as cancelled: a
      passenger who looks the run up must learn that it will not run.
    - Counted as unused: added, duplicated, new, unscheduled and replacement trips; updates without
      a trip id or a start date (RailSpot never guesses the service date); entities marked deleted.
    - Ignored: vehicle positions, alerts and other entities; trip-level delays, assigned stops,
      occupancy, and the uncertainty of times, whose statistical meaning the format leaves open.

Rejection
    A payload that is not a well-formed feed, lacks a required field, uses an unknown value of an
    enumeration or a differential update, or was created in the future is rejected whole. A trip
    update with implausible values (a malformed start date, a delay beyond a day, a measurement in
    the future) is refused alone and counted; the rest of the feed is used.
"""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Literal

from railspot_api.application.live import FailureKind, LiveSourceError
from railspot_api.domain.errors import DomainError
from railspot_api.domain.live import (
    LiveFeed,
    RunUpdate,
    StatedDelay,
    StatedInstant,
    StopUpdate,
    StopUpdateKind,
)
lazy from railspot_api.domain.live import EventUpdate

MAX_FEED_BYTES = 16 * 1024 * 1024
"""Largest feed accepted: the trip updates of a regional network take a few megabytes at most."""
FUTURE_TOLERANCE = timedelta(seconds=60)
"""Difference between the source's clock and RailSpot's accepted for creation and measurement."""
VERSIONS = frozenset({"1.0", "2.0"})

_VARINT, _FIXED64, _LENGTH, _FIXED32 = 0, 1, 2, 5
_FIXED_SIZES = {_FIXED64: 8, _FIXED32: 4}
_MAX_VARINT_BYTES = 10
_MAX_FIELD_NUMBER = (1 << 29) - 1
_LOW_32 = (1 << 32) - 1
_START_DATE = re.compile(r"[0-9]{8}")

# FeedHeader.Incrementality
_FULL_DATASET = 0
# TripDescriptor.ScheduleRelationship: SCHEDULED 0, ADDED 1, UNSCHEDULED 2, CANCELED 3,
# REPLACEMENT 5, DUPLICATED 6, DELETED 7, NEW 8 (4 is not defined).
_RUNNING = 0
_CANCELLED = frozenset({3, 7})
_UNUSED = frozenset({1, 2, 5, 6, 8})
# TripUpdate.StopTimeUpdate.ScheduleRelationship: SCHEDULED 0, SKIPPED 1, NO_DATA 2, UNSCHEDULED 3.
_STOP_KINDS = {0: StopUpdateKind.TIMES, 1: StopUpdateKind.SKIPPED, 2: StopUpdateKind.NO_DATA}
_STOP_UNSCHEDULED = 3

type _Event = tuple[Literal["instant", "delay"], int]


def _invalid(detail: str) -> LiveSourceError:
    return LiveSourceError(FailureKind.INVALID_PAYLOAD, detail)


def _out_of_contract(detail: str) -> LiveSourceError:
    return LiveSourceError(FailureKind.OUT_OF_CONTRACT, detail)


def _varint(data: memoryview, position: int, name: str) -> tuple[int, int]:
    """The base-128 number at ``position`` and the position after it."""
    result = 0
    for index in range(_MAX_VARINT_BYTES):
        if position + index >= len(data):
            message = f"{name} ends inside a number"
            raise _invalid(message)
        byte = data[position + index]
        result |= (byte & 0x7F) << (7 * index)
        if byte < 0x80:  # noqa: PLR2004 # No continuation bit: the last byte of the number.
            if result >> 64:
                message = f"{name} has a number beyond 64 bits"
                raise _invalid(message)
            return result, position + index + 1
    message = f"{name} has a number longer than {_MAX_VARINT_BYTES} bytes"
    raise _invalid(message)


def _span(data: memoryview, position: int, length: int, name: str) -> tuple[memoryview, int]:
    """The ``length`` bytes at ``position`` and the position after them."""
    end = position + length
    if end > len(data):
        message = f"{name} ends inside a field"
        raise _invalid(message)
    return data[position:end], end


class WireMessage:
    """The fields of one Protocol Buffers message, by number, in the order they appear.

    Nested messages are read only when asked for, so a skipped field costs no recursion.
    """

    def __init__(self, data: memoryview, name: str) -> None:
        """Split ``data`` into fields.

        Raises:
            LiveSourceError: ``invalid-payload`` if ``data`` is not a well-formed message.
        """
        self._name = name
        self._types: dict[int, int] = {}
        self._numbers: dict[int, list[int]] = {}
        self._spans: dict[int, list[memoryview]] = {}
        position = 0
        while position < len(data):
            key, position = _varint(data, position, name)
            number, wire_type = key >> 3, key & 0x7
            if not 1 <= number <= _MAX_FIELD_NUMBER:
                message = f"{name} has a field numbered {number}"
                raise _invalid(message)
            if self._types.setdefault(number, wire_type) != wire_type:
                message = f"{name} gives field {number} with two wire types"
                raise _invalid(message)
            if wire_type == _VARINT:
                value, position = _varint(data, position, name)
                self._numbers.setdefault(number, []).append(value)
            elif wire_type == _LENGTH:
                length, position = _varint(data, position, name)
                span, position = _span(data, position, length, name)
                self._spans.setdefault(number, []).append(span)
            elif wire_type in _FIXED_SIZES:
                _, position = _span(data, position, _FIXED_SIZES[wire_type], name)
            else:
                message = f"{name} uses wire type {wire_type}, which GTFS-Realtime does not use"
                raise _invalid(message)

    def _require(self, number: int, wire_type: int, field: str) -> None:
        if self._types.get(number, wire_type) != wire_type:
            message = f"{self._name}.{field} has the wrong wire type"
            raise _invalid(message)

    def number(self, number: int, field: str) -> int | None:
        """The last value of a number field, as its unsigned 64-bit pattern, if any."""
        self._require(number, _VARINT, field)
        values = self._numbers.get(number)
        return values[-1] if values else None

    def text(self, number: int, field: str) -> str | None:
        """The last value of a string field, if any.

        Raises:
            LiveSourceError: ``invalid-payload`` if it is not UTF-8.
        """
        self._require(number, _LENGTH, field)
        values = self._spans.get(number)
        if not values:
            return None
        try:
            return bytes(values[-1]).decode("utf-8")
        except UnicodeDecodeError as error:
            message = f"{self._name}.{field} is not UTF-8"
            raise _invalid(message) from error

    def message(self, number: int, name: str) -> WireMessage | None:
        """The singular message field ``number``, if present.

        Raises:
            LiveSourceError: ``invalid-payload`` if it is given twice or is malformed.
        """
        found = self.messages(number, name)
        if len(found) > 1:
            message = f"{self._name}.{name} is given {len(found)} times; merging is not supported"
            raise _invalid(message)
        return found[0] if found else None

    def messages(self, number: int, name: str) -> list[WireMessage]:
        """Every value of the repeated message field ``number``, in order."""
        self._require(number, _LENGTH, name)
        return [WireMessage(span, name) for span in self._spans.get(number, [])]


def _int32(value: int | None) -> int | None:
    """A number field read as a signed 32-bit integer."""
    if value is None:
        return None
    low = value & _LOW_32
    return low - (1 << 32) if low >> 31 else low


def _uint32(value: int | None) -> int | None:
    return None if value is None else value & _LOW_32


def _int64(value: int | None) -> int | None:
    if value is None:
        return None
    return value - (1 << 64) if value >> 63 else value


def _instant(seconds: int, what: str) -> datetime:
    """POSIX ``seconds`` as a UTC instant.

    Raises:
        DomainError: if no calendar date holds them.
    """
    try:
        return datetime.fromtimestamp(seconds, tz=UTC)
    except (OverflowError, OSError, ValueError) as error:
        message = f"{what} {seconds} is not a representable time"
        raise DomainError(message) from error


def decode_feed(payload: bytes, *, received_at: datetime) -> LiveFeed:
    """The trip updates of the GTFS-Realtime feed ``payload``, received at ``received_at``.

    Raises:
        LiveSourceError: ``invalid-payload`` if the payload is not a well-formed feed,
            ``out-of-contract`` if it breaks a rule of the module documentation.
    """
    if len(payload) > MAX_FEED_BYTES:
        message = f"the feed has {len(payload)} bytes, more than {MAX_FEED_BYTES}"
        raise _out_of_contract(message)
    feed = WireMessage(memoryview(payload), "FeedMessage")
    created_at = _header(feed.message(1, "FeedHeader"), received_at)
    updates: list[RunUpdate] = []
    unused = rejected = 0
    for entity in feed.messages(2, "FeedEntity"):
        if entity.text(1, "id") is None:
            message = "an entity has no id"
            raise _invalid(message)
        trip_update = entity.message(3, "TripUpdate")
        if trip_update is None:
            continue
        if entity.number(2, "is_deleted"):
            unused += 1
            continue
        outcome = _trip_update(trip_update, created_at, received_at)
        if isinstance(outcome, RunUpdate):
            updates.append(outcome)
        elif outcome == "unused":
            unused += 1
        else:
            rejected += 1
    try:
        return LiveFeed(
            created_at=created_at, updates=tuple(updates), unused=unused, rejected=rejected
        )
    except DomainError as error:
        raise _out_of_contract(str(error)) from error


def _header(header: WireMessage | None, received_at: datetime) -> datetime:
    """The creation time of a feed with a supported header."""
    if header is None:
        message = "the feed has no header"
        raise _invalid(message)
    version = header.text(1, "gtfs_realtime_version")
    if version is None:
        message = "the header has no version"
        raise _invalid(message)
    if version not in VERSIONS:
        message = f"version {version!r} is not supported"
        raise _out_of_contract(message)
    if _int32(header.number(2, "incrementality")) not in {None, _FULL_DATASET}:
        message = "only full datasets are supported"
        raise _out_of_contract(message)
    created = header.number(3, "timestamp")
    if created is None:
        message = "the header has no creation time, so the freshness of the feed is unknown"
        raise _out_of_contract(message)
    try:
        created_at = _instant(created, "the creation time")
    except DomainError as error:
        raise _out_of_contract(str(error)) from error
    if created_at > received_at + FUTURE_TOLERANCE:
        message = f"the feed was created in the future, at {created_at.isoformat()}"
        raise _out_of_contract(message)
    return created_at


def _trip_update(
    message: WireMessage, created_at: datetime, received_at: datetime
) -> RunUpdate | Literal["unused", "rejected"]:
    """The run update of a trip update, or why it is not used."""
    trip = message.message(1, "TripDescriptor")
    if trip is None:
        detail = "a trip update has no trip"
        raise _invalid(detail)
    relationship = _int32(trip.number(4, "schedule_relationship"))
    if relationship in _UNUSED:
        return "unused"
    if relationship not in {None, _RUNNING, *_CANCELLED}:
        detail = f"trip schedule relationship {relationship} is not defined"
        raise _out_of_contract(detail)
    stops = [_RawStop.of(stop) for stop in message.messages(2, "StopTimeUpdate")]
    trip_id, start_date = trip.text(1, "trip_id"), trip.text(3, "start_date")
    if not trip_id or not start_date:
        return "unused"
    cancelled = relationship in _CANCELLED
    measured = message.number(4, "timestamp")
    try:
        return RunUpdate(
            trip_id=trip_id,
            service_date=_service_date(start_date),
            measured_at=created_at if measured is None else _measured_at(measured, received_at),
            cancelled=cancelled,
            stops=() if cancelled else tuple(stop.build() for stop in stops),
        )
    except DomainError:
        return "rejected"


@dataclass(frozen=True, slots=True)
class _RawStop:
    """A stop time update checked for structure; its values are checked when it is built.

    Structural faults reject the feed; implausible values reject only the run's update.
    """

    sequence: int | None
    stop_id: str | None
    kind: StopUpdateKind
    arrival: _Event | None
    departure: _Event | None

    @classmethod
    def of(cls, message: WireMessage) -> _RawStop:
        """Read a stop time update.

        Raises:
            LiveSourceError: if its structure breaks the format.
        """
        sequence = _uint32(message.number(1, "stop_sequence"))
        stop_id = message.text(4, "stop_id") or None
        if sequence is None and stop_id is None:
            detail = "a stop time update names no stop"
            raise _invalid(detail)
        relationship = _int32(message.number(5, "schedule_relationship"))
        if relationship == _STOP_UNSCHEDULED:
            detail = "an unscheduled stop time update belongs to an unscheduled trip"
            raise _out_of_contract(detail)
        kind = _STOP_KINDS.get(_RUNNING if relationship is None else relationship)
        if kind is None:
            detail = f"stop time schedule relationship {relationship} is not defined"
            raise _out_of_contract(detail)
        if kind is not StopUpdateKind.TIMES:
            return cls(sequence, stop_id, kind, None, None)
        arrival, departure = _event(message, 2, "arrival"), _event(message, 3, "departure")
        if arrival is None and departure is None:
            detail = "a stop time update with times states neither an arrival nor a departure"
            raise _invalid(detail)
        return cls(sequence, stop_id, kind, arrival, departure)

    def build(self) -> StopUpdate:
        """The stop update.

        Raises:
            DomainError: if a stated value is implausible.
        """
        return StopUpdate(
            sequence=self.sequence,
            stop_id=self.stop_id,
            kind=self.kind,
            arrival=_stated(self.arrival),
            departure=_stated(self.departure),
        )


def _event(message: WireMessage, number: int, name: str) -> _Event | None:
    """The time stated by a stop time event: its instant if given, otherwise its delay."""
    event = message.message(number, name)
    if event is None:
        return None
    time = _int64(event.number(2, "time"))
    if time is not None:
        return ("instant", time)
    delay = _int32(event.number(1, "delay"))
    if delay is not None:
        return ("delay", delay)
    detail = f"a stop time event ({name}) states neither a time nor a delay"
    raise _invalid(detail)


def _stated(event: _Event | None) -> EventUpdate | None:
    if event is None:
        return None
    form, value = event
    if form == "instant":
        return StatedInstant(_instant(value, "an expected time"))
    return StatedDelay(value)


def _measured_at(seconds: int, received_at: datetime) -> datetime:
    """When the source measured a run's progress.

    Raises:
        DomainError: if the instant is not representable or lies in the future.
    """
    measured_at = _instant(seconds, "the measurement")
    if measured_at > received_at + FUTURE_TOLERANCE:
        message = f"the measurement at {measured_at.isoformat()} lies in the future"
        raise DomainError(message)
    return measured_at


def _service_date(text: str) -> date:
    """A GTFS-Realtime start date, ``YYYYMMDD``.

    Raises:
        DomainError: if it is not one.
    """
    if not _START_DATE.fullmatch(text):
        message = f"start date {text!r} is not YYYYMMDD"
        raise DomainError(message)
    try:
        return date(int(text[:4]), int(text[4:6]), int(text[6:]))
    except ValueError as error:
        message = f"start date {text!r} is not a calendar date"
        raise DomainError(message) from error

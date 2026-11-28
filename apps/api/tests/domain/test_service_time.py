from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from railspot_api.domain.errors import DomainError
from railspot_api.domain.service_time import (
    MAX_SERVICE_SECONDS,
    SECONDS_PER_DAY,
    ServiceTime,
    reference_instant,
    scheduled_instant,
)

ROME = ZoneInfo("Europe/Rome")
SPRING_FORWARD = date(2026, 3, 29)  # 02:00 CET becomes 03:00 CEST
FALL_BACK = date(2026, 10, 25)  # 03:00 CEST becomes 02:00 CET
EIGHT = ServiceTime.parse("08:00:00")

service_dates = st.dates(min_value=date(2000, 1, 1), max_value=date(2099, 12, 31))
service_times = st.builds(ServiceTime, st.integers(0, MAX_SERVICE_SECONDS))


@pytest.mark.parametrize(
    ("text", "seconds"),
    [("00:00:00", 0), ("8:05:09", 29_109), ("23:59:59", 86_399), ("25:10:00", 90_600)],
)
def test_service_times_parse_gtfs_notation(text: str, seconds: int) -> None:
    assert ServiceTime.parse(text) == ServiceTime(seconds)


@pytest.mark.parametrize("text", ["", "8:5:09", "08:60:00", "08:00:61", "-1:00:00", "08:00", "x"])
def test_malformed_service_times_are_rejected(text: str) -> None:
    with pytest.raises(DomainError, match="expected H:MM:SS"):
        ServiceTime.parse(text)


@pytest.mark.parametrize("seconds", [-1, MAX_SERVICE_SECONDS + 1])
def test_service_times_are_bounded(seconds: int) -> None:
    with pytest.raises(DomainError, match="must be within"):
        ServiceTime(seconds)


@given(service_times)
def test_formatting_and_parsing_round_trip(service_time: ServiceTime) -> None:
    assert ServiceTime.parse(str(service_time)) == service_time


def test_reference_instant_is_local_midnight_on_ordinary_days() -> None:
    assert reference_instant(date(2026, 12, 1), ROME) == datetime(2026, 11, 30, 23, tzinfo=UTC)
    assert reference_instant(date(2026, 7, 1), ROME) == datetime(2026, 6, 30, 22, tzinfo=UTC)


def test_spring_forward_day_follows_the_noon_minus_twelve_hours_rule() -> None:
    # Noon is 10:00 UTC, so the reference is 22:00 UTC: 23:00 CET of the day before.
    assert reference_instant(SPRING_FORWARD, ROME) == datetime(2026, 3, 28, 22, tzinfo=UTC)
    assert scheduled_instant(SPRING_FORWARD, EIGHT, ROME) == datetime(2026, 3, 29, 6, tzinfo=UTC)


def test_fall_back_day_follows_the_noon_minus_twelve_hours_rule() -> None:
    # Noon is 11:00 UTC, so the reference is 23:00 UTC: 01:00 CEST.
    assert reference_instant(FALL_BACK, ROME) == datetime(2026, 10, 24, 23, tzinfo=UTC)
    assert scheduled_instant(FALL_BACK, EIGHT, ROME) == datetime(2026, 10, 25, 7, tzinfo=UTC)


@given(service_dates)
def test_noon_is_always_local_noon(service_date: date) -> None:
    noon = scheduled_instant(service_date, ServiceTime.parse("12:00:00"), ROME).astimezone(ROME)

    assert (noon.date(), noon.time()) == (service_date, time(12))


@given(service_dates, service_times, service_times)
def test_durations_are_preserved_on_every_day(
    service_date: date, first: ServiceTime, second: ServiceTime
) -> None:
    difference = scheduled_instant(service_date, second, ROME) - scheduled_instant(
        service_date, first, ROME
    )

    assert difference == timedelta(seconds=second.seconds - first.seconds)


@given(service_dates, st.integers(0, SECONDS_PER_DAY - 1))
def test_times_are_wall_clock_times_on_days_without_a_change(
    service_date: date, seconds: int
) -> None:
    start = datetime.combine(service_date, time(), tzinfo=ROME)
    end = datetime.combine(service_date + timedelta(days=1), time(), tzinfo=ROME)
    assume(start.utcoffset() == end.utcoffset())

    instant = scheduled_instant(service_date, ServiceTime(seconds), ROME)

    assert instant.tzinfo is UTC
    # Both sides carry the same tzinfo, so Python compares wall-clock readings: the claim here.
    assert instant.astimezone(ROME) == start + timedelta(seconds=seconds)


def test_skipped_noon_is_rejected() -> None:
    # Samoa skipped 30 December 2011 entirely when it moved across the date line.
    with pytest.raises(DomainError, match="does not exist"):
        reference_instant(date(2011, 12, 30), ZoneInfo("Pacific/Apia"))


def test_repeated_noon_is_rejected() -> None:
    # Juneau set its clocks back a day on 19 October 1867, when Alaska moved from Russian to
    # American time: noon of that date happened twice.
    with pytest.raises(DomainError, match="ambiguous"):
        reference_instant(date(1867, 10, 19), ZoneInfo("America/Juneau"))

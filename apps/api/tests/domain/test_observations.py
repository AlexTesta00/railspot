import calendar
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.errors import DomainError
from railspot_api.domain.observations import (
    MAX_COACH_NUMBER,
    CoachPosition,
    FrontOfTrain,
    NumberedCoach,
    Observation,
    ObservationKind,
    ObservedRun,
    minute_of,
    months_after,
    normalise_track,
)

RUN = ObservedRun(
    timetable="synthetic-timetable",
    trip_id="SYN-1",
    service_date=date(2026, 12, 1),
    number="090001",
)
RECEIVED = datetime(2026, 12, 1, 7, 31, 42, 123_456, tzinfo=UTC)
INSTANTS = st.datetimes(
    min_value=datetime(2000, 1, 1),  # noqa: DTZ001 # Hypothesis takes naive bounds and adds UTC.
    max_value=datetime(2090, 12, 31),  # noqa: DTZ001 # Hypothesis takes naive bounds and adds UTC.
    timezones=st.just(UTC),
)


def _observation(track: str = "16", position: CoachPosition | None = None) -> Observation:
    return Observation(
        id=uuid4(),
        station_id="alfa",
        run=RUN,
        track=track,
        position=position,
        received_at=RECEIVED,
        notice="2026-11-30",
    )


def test_a_platform_report_keeps_only_its_minute_and_expires_twelve_months_later() -> None:
    report = _observation()

    assert report.kind is ObservationKind.PLATFORM
    assert report.run.number == "90001"
    assert report.received_at == datetime(2026, 12, 1, 7, 31, tzinfo=UTC)
    assert report.kept_until == datetime(2027, 12, 1, 7, 31, tzinfo=UTC)


def test_a_coach_position_names_the_part_of_the_train_and_the_sector() -> None:
    front = _observation(position=CoachPosition(FrontOfTrain(), " c "))
    coach = _observation(position=CoachPosition(NumberedCoach(7), "D"))

    assert front.kind is ObservationKind.COACH_POSITION
    assert front.position == CoachPosition(FrontOfTrain(), "C")
    assert coach.position is not None
    assert coach.position.part == NumberedCoach(7)


@pytest.mark.parametrize(
    ("raw", "track"),
    [
        ("16", "16"),
        ("  1   Est ", "1 Est"),
        ("2Ovest", "2Ovest"),
        ("10 - 11", "10 - 11"),
        ("20bis", "20bis"),
    ],
)
def test_tracks_are_kept_as_the_signs_name_them(raw: str, track: str) -> None:
    assert normalise_track(raw) == track


@pytest.mark.parametrize(
    "raw", ["", " ", "-1", "1-", "binario sedici!", "12345678901234567", "1_2"]
)
def test_impossible_tracks_are_rejected(raw: str) -> None:
    with pytest.raises(DomainError, match="invalid track"):
        normalise_track(raw)


@pytest.mark.parametrize(
    ("build", "message"),
    [
        (lambda: NumberedCoach(0), "within 1 and 99"),
        (lambda: NumberedCoach(MAX_COACH_NUMBER + 1), "within 1 and 99"),
        (lambda: CoachPosition(FrontOfTrain(), "AB"), "single letter"),
        (lambda: CoachPosition(FrontOfTrain(), "7"), "single letter"),
        (lambda: _observation(track="!"), "invalid track"),
        (
            lambda: ObservedRun(
                timetable="Bad Id", trip_id="T", service_date=RUN.service_date, number="1"
            ),
            "kebab-case",
        ),
        (
            lambda: ObservedRun(
                timetable="t", trip_id=" ", service_date=RUN.service_date, number="1"
            ),
            "empty",
        ),
        (
            lambda: ObservedRun(
                timetable="t", trip_id="T", service_date=RUN.service_date, number="FR 1"
            ),
            "invalid train number",
        ),
        (lambda: months_after(RECEIVED, -1), "not be negative"),
        (lambda: minute_of(datetime(2026, 12, 1)), "timezone-aware"),  # noqa: DTZ001 # Naive on purpose.
    ],
    ids=[
        "coach-zero",
        "coach-high",
        "sector-two",
        "sector-digit",
        "track",
        "timetable",
        "trip",
        "number",
        "months",
        "naive",
    ],
)
def test_impossible_reports_are_rejected(build: object, message: str) -> None:
    assert callable(build)
    with pytest.raises(DomainError, match=message):
        build()


@pytest.mark.parametrize(
    ("instant", "expected"),
    [
        (datetime(2024, 2, 29, 12, tzinfo=UTC), datetime(2025, 2, 28, 12, tzinfo=UTC)),
        (datetime(2026, 3, 31, 12, tzinfo=UTC), datetime(2027, 3, 31, 12, tzinfo=UTC)),
        (datetime(2026, 12, 31, 23, 59, tzinfo=UTC), datetime(2027, 12, 31, 23, 59, tzinfo=UTC)),
    ],
)
def test_twelve_months_end_on_the_same_day_or_on_the_last_day_of_the_month(
    instant: datetime, expected: datetime
) -> None:
    assert months_after(instant, 12) == expected


@given(INSTANTS, st.integers(0, 60))
def test_months_move_the_calendar_month_and_never_overflow_it(
    instant: datetime, months: int
) -> None:
    later = months_after(instant, months)

    assert (later.year * 12 + later.month) - (instant.year * 12 + instant.month) == months
    assert later.day == min(instant.day, calendar.monthrange(later.year, later.month)[1])
    assert later.time() == instant.time()
    assert later >= instant


@given(INSTANTS)
def test_twelve_months_last_a_year_of_365_or_366_days_or_one_less_after_a_leap_day(
    instant: datetime,
) -> None:
    kept = months_after(minute_of(instant), 12) - minute_of(instant)

    assert timedelta(days=364) <= kept <= timedelta(days=366)

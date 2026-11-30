from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.calendar import Weekday, WeeklyPattern, active_dates
from railspot_api.domain.errors import DomainError
from railspot_api.domain.geo import GeoPoint
from railspot_api.domain.provenance import Provenance, Status
from railspot_api.domain.service_time import ServiceTime
from railspot_api.domain.timetable import (
    PLATFORM_NOT_COVERED,
    Mode,
    ScheduledStop,
    ScheduledTrip,
    TrainRun,
    normalise_train_number,
    run_on,
)

ROME = ZoneInfo("Europe/Rome")
DATES = st.dates(min_value=date(2026, 1, 1), max_value=date(2027, 12, 31))
TIMETABLE = Provenance(
    source="trenord-gtfs",
    retrieved_at=datetime(2026, 11, 28, tzinfo=UTC),
    status=Status.SCHEDULED,
    valid_from=datetime(2026, 7, 25, 22, tzinfo=UTC),
    valid_until=datetime(2026, 12, 12, 23, tzinfo=UTC),
)


@st.composite
def patterns(draw: st.DrawFn) -> WeeklyPattern:
    start = draw(DATES)
    end = draw(st.dates(min_value=start, max_value=start + timedelta(days=120)))
    weekdays = draw(st.frozensets(st.sampled_from(Weekday)))
    return WeeklyPattern(start, end, weekdays)


def _stop(sequence: int, arrival: str | None, departure: str | None) -> ScheduledStop:
    return ScheduledStop(
        sequence=sequence,
        stop_id=f"S0{sequence}",
        stop_name=f"Stop {sequence}",
        location=GeoPoint(45.0, 9.0) if sequence else None,
        arrival=None if arrival is None else ServiceTime.parse(arrival),
        departure=None if departure is None else ServiceTime.parse(departure),
    )


def _trip(*stops: ScheduledStop, numbers: tuple[str, ...] = ("02612",)) -> ScheduledTrip:
    return ScheduledTrip(
        trip_id="2612-2026",
        operator="Trenord",
        numbers=numbers,
        mode=Mode.RAIL,
        route="R4",
        headsign="Milano Centrale",
        stops=stops
        or (
            _stop(1, None, "23:50:00"),
            _stop(2, "24:10:00", "24:12:00"),
            _stop(3, "24:40:00", None),
        ),
    )


def test_weekly_patterns_select_their_weekdays() -> None:
    pattern = WeeklyPattern(date(2026, 11, 30), date(2026, 12, 6), frozenset({Weekday.SATURDAY}))

    assert pattern.dates() == {date(2026, 12, 5)}
    with pytest.raises(DomainError, match="after its end"):
        WeeklyPattern(date(2026, 12, 6), date(2026, 11, 30), frozenset())


@given(
    st.one_of(st.none(), patterns()),
    st.frozensets(DATES, max_size=8),
    st.frozensets(DATES, max_size=8),
)
def test_active_dates_apply_additions_and_removals(
    pattern: WeeklyPattern | None, added: frozenset[date], removed: frozenset[date]
) -> None:
    removed -= added

    dates = active_dates(pattern, added, removed)

    assert added <= dates
    assert not dates & removed
    base = pattern.dates() if pattern else frozenset()
    assert dates <= base | added
    assert all(day.weekday() in pattern.weekdays for day in dates - added) if pattern else True


def test_a_date_cannot_be_both_added_and_removed() -> None:
    with pytest.raises(DomainError, match="both added and removed"):
        active_dates(None, [date(2026, 12, 1)], [date(2026, 12, 1)])


@pytest.mark.parametrize(
    ("raw", "number"), [("04042", "4042"), (" 2612 ", "2612"), ("1001a", "1001A"), ("000", "0")]
)
def test_train_numbers_are_normalised(raw: str, number: str) -> None:
    assert normalise_train_number(raw) == number


@pytest.mark.parametrize("raw", ["", "12-34", "FR 8810", "12345678901"])
def test_invalid_train_numbers_are_rejected(raw: str) -> None:
    with pytest.raises(DomainError, match="invalid train number"):
        normalise_train_number(raw)


@given(st.text(alphabet="0123456789ABCDEFabcdef", min_size=1, max_size=10))
def test_normalising_twice_changes_nothing(raw: str) -> None:
    assert normalise_train_number(normalise_train_number(raw)) == normalise_train_number(raw)


def test_runs_have_utc_instants_after_midnight_and_no_platform() -> None:
    run = run_on(_trip(), date(2026, 12, 1), ROME, TIMETABLE)

    first, second, last = run.calls
    assert run.numbers == ("2612",)
    assert first.arrival is None
    assert first.departure == datetime(2026, 12, 1, 22, 50, tzinfo=UTC)
    assert second.arrival == datetime(2026, 12, 1, 23, 10, tzinfo=UTC)
    assert last.arrival == datetime(2026, 12, 1, 23, 40, tzinfo=UTC)
    assert last.departure is None
    assert {call.platform for call in run.calls} == {PLATFORM_NOT_COVERED}


def test_runs_come_from_scheduled_data() -> None:
    run = run_on(_trip(), date(2026, 12, 1), ROME, TIMETABLE)
    observed = Provenance(
        source="trenord-gtfs", retrieved_at=TIMETABLE.retrieved_at, status=Status.OBSERVED
    )

    with pytest.raises(DomainError, match="status 'scheduled'"):
        TrainRun(
            trip_id=run.trip_id,
            operator=run.operator,
            numbers=run.numbers,
            service_date=run.service_date,
            mode=run.mode,
            route=run.route,
            headsign=run.headsign,
            calls=run.calls,
            provenance=observed,
        )


@pytest.mark.parametrize(
    ("stops", "message"),
    [
        ((_stop(1, None, "08:00:00"),), "fewer than two stops"),
        ((_stop(2, None, "08:00:00"), _stop(1, "08:10:00", None)), "strictly increasing"),
        ((_stop(1, None, "08:00:00"), _stop(1, "08:10:00", None)), "strictly increasing"),
        ((_stop(1, "07:59:00", None), _stop(2, "08:10:00", None)), "first departure"),
        ((_stop(1, None, "08:00:00"), _stop(2, None, "08:10:00")), "last arrival"),
        ((_stop(1, None, "08:20:00"), _stop(2, "08:10:00", None)), "go backwards"),
    ],
)
def test_trips_are_validated(stops: tuple[ScheduledStop, ...], message: str) -> None:
    with pytest.raises(DomainError, match=message):
        _trip(*stops)


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"sequence": -1}, "must not be negative"),
        ({"stop_id": ""}, "must not be empty"),
        ({"stop_name": " "}, "must not be empty"),
        ({"arrival": ServiceTime(60), "departure": ServiceTime(0)}, "departs before it arrives"),
    ],
)
def test_stops_are_validated(fields: dict[str, object], message: str) -> None:
    values: dict[str, object] = {
        "sequence": 1,
        "stop_id": "S01700",
        "stop_name": "Milano Centrale",
        "location": None,
        "arrival": None,
        "departure": None,
    } | fields
    with pytest.raises(DomainError, match=message):
        ScheduledStop(**values)  # type: ignore[arg-type] # Overrides are test inputs.


def test_trip_identity_fields_are_required() -> None:
    stops = (_stop(1, None, "08:00:00"), _stop(2, "08:10:00", None))
    with pytest.raises(DomainError, match="must not be empty"):
        ScheduledTrip(
            trip_id="",
            operator="Trenord",
            numbers=("1",),
            mode=Mode.RAIL,
            route=None,
            headsign=None,
            stops=stops,
        )
    with pytest.raises(DomainError, match="must not be empty"):
        ScheduledTrip(
            trip_id="t",
            operator="",
            numbers=("1",),
            mode=Mode.RAIL,
            route=None,
            headsign=None,
            stops=stops,
        )


def test_trips_keep_every_public_number_once() -> None:
    stops = (_stop(1, None, "08:00:00"), _stop(2, "08:10:00", None))

    assert _trip(*stops, numbers=("18389", "018389", "18390")).numbers == ("18389", "18390")
    with pytest.raises(DomainError, match="no public number"):
        _trip(*stops, numbers=())

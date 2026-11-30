from datetime import UTC, date, datetime, timedelta
lazy from collections.abc import Callable

import pytest
from hypothesis import given
from hypothesis import strategies as st

from live_testing import SERVICE_DATE, runs, scheduled_run
from railspot_api.domain.errors import DomainError
from railspot_api.domain.live import (
    MAX_DELAY_S,
    CallLiveState,
    Freshness,
    FreshnessPolicy,
    LiveEvent,
    LiveFeed,
    RunUpdate,
    StatedDelay,
    StatedInstant,
    StopUpdate,
    StopUpdateKind,
    age_of,
    apply_update,
    delay_of,
)
lazy from railspot_api.domain.timetable import TrainRun

MEASURED = datetime(2026, 12, 1, 7, 30, tzinfo=UTC)
TWENTY_STOPS = scheduled_run([(600, 60)] * 19)
"""Twenty stops ten minutes apart, with one-minute dwells: 08:00, 08:10-08:11, ..."""


def _times(
    sequence: int, *, arrival: int | None = None, departure: int | None = None
) -> StopUpdate:
    return StopUpdate(
        sequence=sequence,
        stop_id=None,
        kind=StopUpdateKind.TIMES,
        arrival=None if arrival is None else StatedDelay(arrival),
        departure=None if departure is None else StatedDelay(departure),
    )


def _marked(sequence: int, kind: StopUpdateKind) -> StopUpdate:
    return StopUpdate(sequence=sequence, stop_id=None, kind=kind)


def _update(run: TrainRun, *stops: StopUpdate) -> RunUpdate:
    return RunUpdate(
        trip_id=run.trip_id, service_date=run.service_date, measured_at=MEASURED, stops=stops
    )


def _delays(run: TrainRun, *stops: StopUpdate) -> list[tuple[int | None, int | None]]:
    """The arrival and departure delay of every call, None where unknown."""
    live = apply_update(run, _update(run, *stops))
    return [
        (
            None if call.arrival is None else call.arrival.delay_s,
            None if call.departure is None else call.departure.delay_s,
        )
        for call in live.calls
    ]


def test_the_example_of_the_reference() -> None:
    """GTFS-Realtime trip updates, example 2: 300 s at stop 3, 60 s at stop 8, no data from 10."""
    delays = _delays(
        TWENTY_STOPS,
        _times(3, arrival=300),
        _times(8, arrival=60),
        _marked(10, StopUpdateKind.NO_DATA),
    )

    assert delays[0:2] == [(None, None)] * 2
    assert delays[2:7] == [(300, 300)] * 5
    assert delays[7:9] == [(60, 60)] * 2
    assert delays[9:] == [(None, None)] * 11
    live = apply_update(TWENTY_STOPS, _update(TWENTY_STOPS, _times(3, arrival=300)))
    assert live.calls[2].arrival == LiveEvent(
        datetime(2026, 12, 1, 7, 26, tzinfo=UTC), 300, stated=True
    ), "08:21 in Rome, 07:21 UTC, plus five minutes"
    assert live.calls[2].departure is not None
    assert not live.calls[2].departure.stated, "the departure is propagated from the arrival"
    assert [call.state for call in live.calls[:3]] == [
        CallLiveState.NO_DATA,
        CallLiveState.NO_DATA,
        CallLiveState.EXPECTED,
    ]


def test_skipped_calls_have_no_time_and_keep_the_delay() -> None:
    live = apply_update(
        TWENTY_STOPS,
        _update(TWENTY_STOPS, _times(2, departure=120), _marked(3, StopUpdateKind.SKIPPED)),
    )

    assert live.calls[2].state is CallLiveState.SKIPPED
    assert live.calls[2].arrival is None
    assert live.calls[2].departure is None
    assert live.calls[3].arrival is not None
    assert live.calls[3].arrival.delay_s == 120
    assert live.at(4) == live.calls[3]
    assert live.at(99) is None


def test_a_departure_stated_apart_from_the_arrival_takes_over() -> None:
    assert _delays(TWENTY_STOPS, _times(2, arrival=300, departure=240))[1:3] == [
        (300, 240),
        (240, 240),
    ]


def test_a_stated_instant_counts_as_its_delay() -> None:
    scheduled = TWENTY_STOPS.calls[1].arrival
    assert scheduled is not None
    instant = StatedInstant(scheduled + timedelta(minutes=7))

    live = apply_update(
        TWENTY_STOPS,
        _update(
            TWENTY_STOPS,
            StopUpdate(sequence=2, stop_id="P2", kind=StopUpdateKind.TIMES, arrival=instant),
        ),
    )

    assert delay_of(instant, scheduled) == 420
    assert live.calls[1].arrival == LiveEvent(scheduled + timedelta(minutes=7), 420, stated=True)


def test_a_cancelled_run_has_no_call_times() -> None:
    update = RunUpdate(
        trip_id=TWENTY_STOPS.trip_id,
        service_date=SERVICE_DATE,
        measured_at=MEASURED,
        cancelled=True,
    )

    live = apply_update(TWENTY_STOPS, update)

    assert live.cancelled
    assert live.calls == ()


def test_calls_are_matched_by_stop_id_when_there_is_no_sequence() -> None:
    by_id = StopUpdate(
        sequence=None, stop_id="P5", kind=StopUpdateKind.TIMES, arrival=StatedDelay(60)
    )

    assert _delays(TWENTY_STOPS, by_id)[4] == (60, 60)


@pytest.mark.parametrize(
    ("stops", "message"),
    [
        ((_times(21, arrival=60),), "no call with stop sequence 21"),
        (
            (
                StopUpdate(
                    sequence=4, stop_id="P5", kind=StopUpdateKind.TIMES, arrival=StatedDelay(0)
                ),
            ),
            "is at stop 'P4', not 'P5'",
        ),
        (
            (
                StopUpdate(
                    sequence=None, stop_id="X", kind=StopUpdateKind.TIMES, arrival=StatedDelay(0)
                ),
            ),
            "names 0 calls",
        ),
        ((_times(5, arrival=60), _times(4, arrival=60)), "do not follow the order"),
        ((_times(5, arrival=60), _times(5, departure=60)), "do not follow the order"),
        ((_times(2, arrival=900), _times(3, arrival=0)), "go backwards at call 3"),
        ((_times(2, arrival=120, departure=0),), "go backwards at call 2"),
    ],
    ids=["unknown-sequence", "wrong-stop", "unknown-stop", "order", "twice", "backwards", "dwell"],
)
def test_updates_that_do_not_fit_the_run_are_rejected(
    stops: tuple[StopUpdate, ...], message: str
) -> None:
    with pytest.raises(DomainError, match=message):
        apply_update(TWENTY_STOPS, _update(TWENTY_STOPS, *stops))


def test_an_update_by_stop_id_needs_a_stop_visited_once() -> None:
    loop = scheduled_run([(600, 60), (600, 60)], stop_ids=["A", "B", "A"])
    stop = StopUpdate(sequence=None, stop_id="A", kind=StopUpdateKind.TIMES, arrival=StatedDelay(0))

    with pytest.raises(DomainError, match="names 2 calls"):
        apply_update(loop, _update(loop, stop))


def test_an_update_of_another_run_is_rejected() -> None:
    other = RunUpdate(trip_id="SYN-2", service_date=SERVICE_DATE, measured_at=MEASURED)
    later = RunUpdate(trip_id="SYN-1", service_date=date(2026, 12, 2), measured_at=MEASURED)

    for update in (other, later):
        with pytest.raises(DomainError, match="does not belong"):
            apply_update(TWENTY_STOPS, update)


@pytest.mark.parametrize(
    ("build", "message"),
    [
        (lambda: StatedDelay(MAX_DELAY_S + 1), "exceeds 86400 s"),
        (lambda: StatedDelay(-MAX_DELAY_S - 1), "exceeds 86400 s"),
        (lambda: StatedInstant(datetime(2026, 12, 1, 8)), "timezone-aware"),  # noqa: DTZ001 # Naive on purpose.
        (lambda: StatedInstant(datetime(2026, 12, 1, 8, 0, 0, 500, tzinfo=UTC)), "to the second"),
        (lambda: StopUpdate(sequence=None, stop_id=None, kind=StopUpdateKind.SKIPPED), "names"),
        (lambda: StopUpdate(sequence=-1, stop_id=None, kind=StopUpdateKind.SKIPPED), "negative"),
        (lambda: StopUpdate(sequence=None, stop_id=" ", kind=StopUpdateKind.SKIPPED), "empty"),
        (lambda: StopUpdate(sequence=1, stop_id=None, kind=StopUpdateKind.TIMES), "states an"),
        (
            lambda: StopUpdate(
                sequence=1, stop_id=None, kind=StopUpdateKind.NO_DATA, arrival=StatedDelay(0)
            ),
            "'no-data' states no times",
        ),
        (
            lambda: RunUpdate(
                trip_id="T",
                service_date=SERVICE_DATE,
                measured_at=MEASURED,
                cancelled=True,
                stops=(_times(1, departure=0),),
            ),
            "has no stop update",
        ),
        (
            lambda: RunUpdate(
                trip_id="T",
                service_date=SERVICE_DATE,
                measured_at=datetime(2026, 12, 1),  # noqa: DTZ001 # Naive on purpose.
            ),
            "aware",
        ),
    ],
    ids=[
        "late",
        "early",
        "naive",
        "fraction",
        "unnamed",
        "negative",
        "blank",
        "empty",
        "data",
        "cancelled",
        "naive-measure",
    ],
)
def test_impossible_updates_are_rejected(build: Callable[[], object], message: str) -> None:
    with pytest.raises(DomainError, match=message):
        build()


def test_an_instant_far_from_the_schedule_is_rejected() -> None:
    scheduled = datetime(2026, 12, 1, 7, tzinfo=UTC)

    with pytest.raises(DomainError, match="exceeds"):
        delay_of(StatedInstant(scheduled + timedelta(days=2)), scheduled)


@given(runs(), st.data(), st.integers(-600, 7_200))
def test_one_delay_shifts_every_later_event(run: TrainRun, data: st.DataObject, delay: int) -> None:
    index = data.draw(st.integers(0, len(run.calls) - 1))
    call = run.calls[index]
    stop = (
        _times(call.sequence, departure=delay)
        if call.arrival is None
        else _times(call.sequence, arrival=delay)
    )

    live = apply_update(run, _update(run, stop))

    for position, (scheduled, expected) in enumerate(zip(run.calls, live.calls, strict=True)):
        if position < index:
            assert expected.state is CallLiveState.NO_DATA
            continue
        for planned, event in (
            (scheduled.arrival, expected.arrival),
            (scheduled.departure, expected.departure),
        ):
            assert (planned is None) == (event is None)
            if planned is not None and event is not None:
                assert event.expected == planned + timedelta(seconds=delay)


@st.composite
def growing_delays(draw: st.DrawFn) -> tuple[TrainRun, list[StopUpdate]]:
    """A run and updates of some of its calls, with delays that never decrease along it."""
    run = draw(runs())
    chosen = sorted(draw(st.sets(st.integers(0, len(run.calls) - 1), min_size=1)))
    delays = sorted(
        draw(st.lists(st.integers(-300, 3_600), min_size=len(chosen), max_size=len(chosen)))
    )
    stops = [
        _times(run.calls[index].sequence, departure=delay)
        if run.calls[index].arrival is None
        else _times(run.calls[index].sequence, arrival=delay)
        for index, delay in zip(chosen, delays, strict=True)
    ]
    return run, stops


@given(growing_delays())
def test_delays_that_never_decrease_keep_the_times_in_order(
    case: tuple[TrainRun, list[StopUpdate]],
) -> None:
    run, stops = case

    live = apply_update(run, _update(run, *stops))

    expected = [
        event.expected
        for call in live.calls
        for event in (call.arrival, call.departure)
        if event is not None
    ]
    assert expected == sorted(expected)
    assert sum(
        event.stated for call in live.calls for event in (call.arrival, call.departure) if event
    ) == len(stops)


@given(growing_delays(), st.integers(-600, 600))
def test_shifting_every_stated_delay_shifts_every_expected_time(
    case: tuple[TrainRun, list[StopUpdate]], shift: int
) -> None:
    run, stops = case
    shifted = [
        StopUpdate(
            sequence=stop.sequence,
            stop_id=None,
            kind=stop.kind,
            arrival=None
            if not isinstance(stop.arrival, StatedDelay)
            else StatedDelay(stop.arrival.seconds + shift),
            departure=None
            if not isinstance(stop.departure, StatedDelay)
            else StatedDelay(stop.departure.seconds + shift),
        )
        for stop in stops
    ]

    before = apply_update(run, _update(run, *stops))
    after = apply_update(run, _update(run, *shifted))

    for old, new in zip(before.calls, after.calls, strict=True):
        assert old.state is new.state
        for first, second in ((old.arrival, new.arrival), (old.departure, new.departure)):
            assert (first is None) == (second is None)
            if first is not None and second is not None:
                assert second.expected - first.expected == timedelta(seconds=shift)


def test_freshness_follows_the_age_of_the_data() -> None:
    policy = FreshnessPolicy(current_for=timedelta(minutes=2), kept_for=timedelta(minutes=30))

    assert policy.freshness(MEASURED, MEASURED + timedelta(minutes=2)) is Freshness.FRESH
    assert policy.freshness(MEASURED, MEASURED + timedelta(minutes=3)) is Freshness.STALE
    assert policy.freshness(MEASURED, MEASURED + timedelta(minutes=30)) is Freshness.STALE
    assert policy.freshness(MEASURED, MEASURED + timedelta(minutes=31)) is Freshness.EXPIRED
    assert policy.freshness(MEASURED, MEASURED - timedelta(seconds=5)) is Freshness.FRESH
    assert age_of(MEASURED, MEASURED - timedelta(seconds=5)) == timedelta(0)


@pytest.mark.parametrize(
    ("current", "kept"), [(0, 60), (120, 60), (-1, 60)], ids=["zero", "longer", "negative"]
)
def test_impossible_freshness_periods_are_rejected(current: int, kept: int) -> None:
    with pytest.raises(DomainError, match="positive period"):
        FreshnessPolicy(current_for=timedelta(seconds=current), kept_for=timedelta(seconds=kept))


def test_a_feed_holds_one_update_per_run() -> None:
    update = RunUpdate(trip_id="SYN-1", service_date=SERVICE_DATE, measured_at=MEASURED)
    feed = LiveFeed(created_at=MEASURED, updates=(update,), unused=2)

    assert feed.update_of("SYN-1", SERVICE_DATE) == update
    assert feed.update_of("SYN-1", date(2026, 12, 2)) is None
    with pytest.raises(DomainError, match="twice"):
        LiveFeed(created_at=MEASURED, updates=(update, update))
    for counts in ({"unused": -1}, {"rejected": -1}):
        with pytest.raises(DomainError, match="not negative"):
            LiveFeed(created_at=MEASURED, updates=(), **counts)

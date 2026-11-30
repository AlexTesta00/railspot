"""The live-feed poller over a fake adapter and a fake registry (no network, no database)."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from railspot_api.application.errors import UnavailableError
from railspot_api.application.live import (
    Circuit,
    FailureKind,
    FeedState,
    LiveFeedConfig,
    LiveFeedPoller,
    LiveSourceError,
    PollingPolicy,
)
from railspot_api.domain.errors import DomainError
from railspot_api.domain.live import FreshnessPolicy, LiveFeed

pytestmark = pytest.mark.anyio

START = datetime(2026, 12, 1, 7, 30, tzinfo=UTC)
CONFIG = LiveFeedConfig(
    source="synthetic-live",
    timetable="synthetic-timetable",
    refresh_every=timedelta(seconds=30),
    freshness=FreshnessPolicy(current_for=timedelta(minutes=2), kept_for=timedelta(minutes=30)),
)


class Clock:
    """A clock the tests move by hand."""

    def __init__(self) -> None:
        """Start at :data:`START`."""
        self.now = START

    def __call__(self) -> datetime:
        """The current instant."""
        return self.now


class Registry:
    """A source registry that enables the live source, or not, or cannot be read."""

    def __init__(self, *, enabled: bool = True, readable: bool = True) -> None:
        """Answer every check with ``enabled``, unless it is not ``readable``."""
        self.is_enabled = enabled
        self.readable = readable

    async def enabled(self, source_id: str) -> bool:
        """Whether the live source is enabled."""
        if not self.readable:
            message = "the database is unavailable"
            raise UnavailableError(message)
        return self.is_enabled and source_id == CONFIG.source


class Reader:
    """An adapter that returns or raises the outcomes it is given, in order."""

    def __init__(self, *outcomes: LiveFeed | LiveSourceError) -> None:
        """Give ``outcomes`` one read at a time."""
        self.outcomes = list(outcomes)
        self.reads = 0

    async def read(self) -> LiveFeed:
        """The next outcome."""
        self.reads += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, LiveSourceError):
            raise outcome
        return outcome


def _feed(created_at: datetime = START) -> LiveFeed:
    return LiveFeed(created_at=created_at, updates=())


def _poller(
    reader: Reader,
    registry: Registry | None = None,
    *,
    clock: Clock | None = None,
    random: float = 0.0,
) -> LiveFeedPoller:
    async def never(_: float) -> None:
        raise AssertionError

    return LiveFeedPoller(
        CONFIG,
        reader,
        registry or Registry(),
        clock=clock or Clock(),
        sleep=never,
        random=lambda: random,
    )


def _unavailable(retry_after: timedelta | None = None) -> LiveSourceError:
    return LiveSourceError(FailureKind.UNAVAILABLE, "status 503", retry_after=retry_after)


async def test_a_feed_is_read_and_kept_at_its_interval() -> None:
    feed = _feed()
    poller = _poller(Reader(feed))

    assert poller.report().state is FeedState.WAITING
    assert await poller.poll() == timedelta(seconds=30)

    report = poller.report()
    assert report.state is FeedState.AVAILABLE
    assert report.feed == feed
    assert report.retrieved_at == START
    assert (report.last_failure, report.consecutive_failures) == (None, 0)
    assert report.circuit is Circuit.CLOSED


async def test_a_source_the_registry_does_not_enable_is_never_read() -> None:
    reader = Reader()
    registry = Registry(enabled=False)
    poller = _poller(reader, registry)

    assert await poller.poll() == timedelta(seconds=30)

    assert reader.reads == 0
    assert poller.report().state is FeedState.NOT_ENABLED


async def test_disabling_a_source_drops_its_data_at_once() -> None:
    registry = Registry()
    poller = _poller(Reader(_feed()), registry)
    await poller.poll()

    registry.is_enabled = False
    await poller.poll()

    report = poller.report()
    assert report.state is FeedState.NOT_ENABLED
    assert report.feed is None
    assert report.retrieved_at is None


async def test_without_the_registry_nothing_is_read() -> None:
    reader = Reader()
    poller = _poller(reader, Registry(readable=False))

    await poller.poll()

    assert reader.reads == 0
    assert poller.report().state is FeedState.REGISTRY_UNAVAILABLE


async def test_failures_back_off_then_open_the_circuit_until_a_read_succeeds() -> None:
    outcomes = [_unavailable() for _ in range(6)]
    poller = _poller(Reader(*outcomes, _feed()))

    delays = [await poller.poll() for _ in range(6)]

    assert delays == [timedelta(seconds=s) for s in (60, 120, 240, 480, 900, 900)]
    report = poller.report()
    assert report.state is FeedState.UNAVAILABLE
    assert (report.consecutive_failures, report.last_failure) == (6, FailureKind.UNAVAILABLE)
    assert report.circuit is Circuit.OPEN
    assert await poller.poll() == timedelta(seconds=30)
    assert poller.report().circuit is Circuit.CLOSED


async def test_a_refusal_of_access_opens_the_circuit_at_once() -> None:
    poller = _poller(Reader(LiveSourceError(FailureKind.UNAUTHORIZED, "status 401")))

    assert await poller.poll() == timedelta(minutes=15)
    assert poller.report().circuit is Circuit.OPEN


async def test_the_wait_a_source_asks_for_is_honoured() -> None:
    poller = _poller(Reader(_unavailable(retry_after=timedelta(minutes=10))))

    assert await poller.poll() == timedelta(minutes=10)


async def test_jitter_lengthens_delays_and_never_shortens_them() -> None:
    poller = _poller(Reader(_feed(), _unavailable()), random=0.999)

    assert timedelta(seconds=30) < await poller.poll() < timedelta(seconds=33)
    assert timedelta(seconds=60) < await poller.poll() < timedelta(seconds=66)


async def test_a_failure_keeps_the_last_feed_until_it_is_too_old() -> None:
    clock = Clock()
    feed = _feed()
    poller = _poller(Reader(feed, _unavailable()), clock=clock)
    await poller.poll()
    await poller.poll()

    clock.now = START + timedelta(minutes=30)
    kept = poller.report()
    clock.now = START + timedelta(minutes=31)
    dropped = poller.report()

    assert (kept.state, kept.feed, kept.last_failure) == (
        FeedState.AVAILABLE,
        feed,
        FailureKind.UNAVAILABLE,
    )
    assert (dropped.state, dropped.feed, dropped.retrieved_at) == (
        FeedState.UNAVAILABLE,
        None,
        None,
    )


async def test_the_poller_runs_until_cancelled() -> None:
    delays: list[float] = []

    async def sleep(seconds: float) -> None:
        delays.append(seconds)
        if len(delays) == 2:
            raise asyncio.CancelledError

    poller = LiveFeedPoller(
        CONFIG,
        Reader(_feed(), _feed()),
        Registry(),
        clock=Clock(),
        sleep=sleep,
        random=lambda: 0.0,
        policy=PollingPolicy(),
    )

    with pytest.raises(asyncio.CancelledError):
        await poller.run()
    assert delays == [30.0, 30.0]


def test_a_feed_needs_a_positive_interval() -> None:
    with pytest.raises(DomainError, match="positive refresh interval"):
        LiveFeedConfig(
            source="synthetic-live",
            timetable="synthetic-timetable",
            refresh_every=timedelta(0),
            freshness=CONFIG.freshness,
        )


def test_a_failure_names_its_kind() -> None:
    error = LiveSourceError(FailureKind.RATE_LIMITED, "status 429", retry_after=timedelta(1))

    assert str(error) == "rate-limited: status 429"
    assert (error.kind, error.detail, error.retry_after) == (
        FailureKind.RATE_LIMITED,
        "status 429",
        timedelta(days=1),
    )

"""Live data: the failures of live sources, and the pollers that keep their last valid feed.

Polling (provider contract §3)
    One poller per configured feed reads it every ``refresh_every`` and never sooner. Before each
    read it asks the source registry whether the source is enabled: a source that is not is never
    read, and its data are dropped at once. After a failure the next read waits twice as long as
    the previous one (exponential backoff), up to the cool-down, and never less than the
    ``Retry-After`` the source asked for. After :attr:`PollingPolicy.failures_to_open` failures in
    a row, or a refusal of access, the circuit opens: the poller waits the cool-down before each
    probe until a read succeeds. Every delay is lengthened at random by up to
    :attr:`PollingPolicy.jitter` of itself, so that processes do not poll in step; none is
    shortened.

Keeping data (provider contract §5)
    A poller keeps only the last valid feed, in memory, and drops it once it is older than the
    period RailSpot may keep the source's data.
"""

import logging
from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
from typing import Protocol
lazy from collections.abc import Awaitable, Callable
lazy from datetime import datetime

from railspot_api.application.errors import UnavailableError
from railspot_api.domain.errors import DomainError
from railspot_api.domain.live import Freshness
lazy from railspot_api.domain.live import FreshnessPolicy, LiveFeed

logger = logging.getLogger(__name__)

_NO_DELAY = timedelta(0)
_MAX_DOUBLINGS = 16


class FailureKind(StrEnum):
    """Why a live source could not be read (provider contract §6)."""

    UNAVAILABLE = "unavailable"
    """No usable answer: a network error, a timeout or a server error."""
    RATE_LIMITED = "rate-limited"
    """The source asked RailSpot to slow down."""
    UNAUTHORIZED = "unauthorized"
    """The source refused RailSpot's credentials or access."""
    INVALID_PAYLOAD = "invalid-payload"
    """The answer is not a well-formed document of the source's format."""
    OUT_OF_CONTRACT = "out-of-contract"
    """The answer breaks what RailSpot relies on: an unsupported version or form, a time in the
    future, an unexpected status, a redirect off the allowed host, an oversized body."""


class LiveSourceError(Exception):
    """A live source could not be read; ``kind`` says why and ``detail`` how.

    ``retry_after`` is the wait the source asked for, if it asked.
    """

    def __init__(
        self, kind: FailureKind, detail: str, *, retry_after: timedelta | None = None
    ) -> None:
        """Keep the kind, the detail and the requested wait of the failure."""
        super().__init__(f"{kind.value}: {detail}")
        self.kind = kind
        self.detail = detail
        self.retry_after = retry_after


class SourceGate(Protocol):
    """The switch of the source registry that lets adapters read a source (provider contract §1)."""

    async def enabled(self, source_id: str) -> bool:
        """Whether an adapter may read ``source_id``; an unknown source may not.

        Raises:
            UnavailableError: if the registry cannot be read.
        """
        ...


class LiveFeedReader(Protocol):
    """Reads the current feed of one live source: the adapter of the provider contract."""

    async def read(self) -> LiveFeed:
        """The feed as the source publishes it now.

        Raises:
            LiveSourceError: if the source cannot be read.
        """
        ...


@dataclass(frozen=True, slots=True, kw_only=True)
class LiveFeedConfig:
    """A configured live feed: its source, the timetable whose runs it updates, its timing."""

    source: str
    timetable: str
    refresh_every: timedelta
    freshness: FreshnessPolicy

    def __post_init__(self) -> None:
        """A positive interval between reads."""
        if self.refresh_every <= _NO_DELAY:
            message = f"feed {self.source!r} needs a positive refresh interval"
            raise DomainError(message)


@dataclass(frozen=True, slots=True, kw_only=True)
class PollingPolicy:
    """How a poller backs off after failures (module documentation)."""

    failures_to_open: int = 5
    cool_down: timedelta = timedelta(minutes=15)
    jitter: float = 0.1


class Circuit(StrEnum):
    """Whether a poller reads at its interval, or only probes after a cool-down."""

    CLOSED = "closed"
    OPEN = "open"


class _Gate(StrEnum):
    """What the source registry said at the last check."""

    UNCHECKED = "unchecked"
    ENABLED = "enabled"
    NOT_ENABLED = "not-enabled"
    UNREADABLE = "unreadable"


class FeedState(StrEnum):
    """What a configured feed can give the use cases now."""

    WAITING = "waiting"
    """Not read yet."""
    NOT_ENABLED = "not-enabled"
    """The source registry does not enable the source, so it is never read."""
    REGISTRY_UNAVAILABLE = "registry-unavailable"
    """The source registry cannot be read, so the source is not read either."""
    AVAILABLE = "available"
    """A valid feed is kept."""
    UNAVAILABLE = "unavailable"
    """No valid feed is kept: reads failed, or the last feed was too old to keep."""


_GATE_STATES = {
    _Gate.UNCHECKED: FeedState.WAITING,
    _Gate.NOT_ENABLED: FeedState.NOT_ENABLED,
    _Gate.UNREADABLE: FeedState.REGISTRY_UNAVAILABLE,
}


@dataclass(frozen=True, slots=True, kw_only=True)
class FeedReport:
    """The state of a configured feed, for the use cases and for operations."""

    config: LiveFeedConfig
    state: FeedState
    feed: LiveFeed | None
    retrieved_at: datetime | None
    last_attempt_at: datetime | None
    last_failure: FailureKind | None
    consecutive_failures: int
    circuit: Circuit


class LiveFeedPoller:
    """Reads one live feed at its interval and keeps its last valid feed (module documentation)."""

    def __init__(  # noqa: PLR0913 # A feed, its adapter, the registry, a policy and three effects.
        self,
        config: LiveFeedConfig,
        reader: LiveFeedReader,
        sources: SourceGate,
        *,
        clock: Callable[[], datetime],
        sleep: Callable[[float], Awaitable[None]],
        random: Callable[[], float],
        policy: PollingPolicy | None = None,
    ) -> None:
        """Poll ``reader`` for ``config`` once the registry in ``sources`` enables it."""
        self.config = config
        self._reader = reader
        self._sources = sources
        self._clock = clock
        self._sleep = sleep
        self._random = random
        self._policy = policy or PollingPolicy()
        self._gate = _Gate.UNCHECKED
        self._feed: LiveFeed | None = None
        self._retrieved_at: datetime | None = None
        self._last_attempt_at: datetime | None = None
        self._last_failure: FailureKind | None = None
        self._failures = 0
        self._circuit = Circuit.CLOSED

    async def run(self) -> None:
        """Poll until cancelled."""
        while True:
            delay = await self.poll()
            await self._sleep(delay.total_seconds())

    async def poll(self) -> timedelta:
        """Read the feed once, if the registry enables its source; the wait before the next read."""
        try:
            enabled = await self._sources.enabled(self.config.source)
        except UnavailableError:
            self._gate = _Gate.UNREADABLE
            return self._later(self.config.refresh_every)
        if not enabled:
            self._gate = _Gate.NOT_ENABLED
            self._feed = self._retrieved_at = None
            return self._later(self.config.refresh_every)
        self._gate = _Gate.ENABLED
        attempt = self._last_attempt_at = self._clock()
        try:
            feed = await self._reader.read()
        except LiveSourceError as error:
            return self._failed(error)
        self._feed, self._retrieved_at = feed, attempt
        self._failures, self._last_failure, self._circuit = 0, None, Circuit.CLOSED
        logger.debug(
            "Live feed read",
            extra={
                "source": self.config.source,
                "updates": len(feed.updates),
                "unused": feed.unused,
                "rejected": feed.rejected,
            },
        )
        return self._later(self.config.refresh_every)

    def _failed(self, error: LiveSourceError) -> timedelta:
        self._failures += 1
        self._last_failure = error.kind
        if (
            self._failures >= self._policy.failures_to_open
            or error.kind is FailureKind.UNAUTHORIZED
        ):
            self._circuit = Circuit.OPEN
        if self._circuit is Circuit.OPEN:
            backoff = self._policy.cool_down
        else:
            doublings = min(self._failures, _MAX_DOUBLINGS)
            backoff = min(self._policy.cool_down, self.config.refresh_every * 2**doublings)
        logger.warning(
            "Live feed not read",
            extra={
                "source": self.config.source,
                "failure": error.kind.value,
                "detail": error.detail,
                "consecutive_failures": self._failures,
                "circuit": self._circuit.value,
            },
        )
        return max(
            self._later(max(backoff, self.config.refresh_every)),
            error.retry_after or _NO_DELAY,
        )

    def _later(self, delay: timedelta) -> timedelta:
        return delay * (1 + self._policy.jitter * self._random())

    def report(self) -> FeedReport:
        """The state of the feed now; a feed older than its keeping period is dropped."""
        feed = self._feed
        if feed is not None:
            freshness = self.config.freshness.freshness(feed.created_at, self._clock())
            if freshness is Freshness.EXPIRED:
                self._feed = self._retrieved_at = feed = None
        if self._gate is not _Gate.ENABLED:
            state = _GATE_STATES[self._gate]
        else:
            state = FeedState.UNAVAILABLE if feed is None else FeedState.AVAILABLE
        return FeedReport(
            config=self.config,
            state=state,
            feed=feed,
            retrieved_at=self._retrieved_at,
            last_attempt_at=self._last_attempt_at,
            last_failure=self._last_failure,
            consecutive_failures=self._failures,
            circuit=self._circuit,
        )

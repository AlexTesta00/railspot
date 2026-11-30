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

Using data (provider contract §2 and §5)
    A run takes the live data of the feed configured for its timetable. They are shown only from
    a feed the registry enables and the display policy allows, with their source, the instant the
    source measured them and their freshness; a stale update is shown with its age and is never
    used as live. Whenever there are no usable live data, the run keeps its scheduled times and the
    answer says why: no feed is configured, the source is not enabled, it has no valid data, it has
    no update for the run (which does not mean that the run is on time), or the update does not
    fit the run's timetable.
"""

import logging
from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
from typing import Protocol
lazy from collections.abc import Awaitable, Callable, Iterable
lazy from datetime import datetime

from railspot_api.application.errors import UnavailableError
from railspot_api.domain.errors import DomainError
from railspot_api.domain.live import Freshness, age_of, apply_update
from railspot_api.domain.provenance import Known, Provenance, Status, Unknown, Validation
lazy from railspot_api.application.display import DisplayPolicy
lazy from railspot_api.domain.live import FreshnessPolicy, LiveCall, LiveFeed, LiveRun, RunUpdate
lazy from railspot_api.domain.provenance import Sourced
lazy from railspot_api.domain.timetable import TrainRun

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


LIVE_NOTE = (
    "Expected times published by the source: estimates that change as the run goes on. Times "
    "of later calls may be propagated from an earlier one, as GTFS-Realtime defines; a stale "
    "update is shown with its age and never used as live."
)


@dataclass(frozen=True, slots=True, kw_only=True)
class LiveRunView:
    """What a live update says about a run, with its freshness and age when answered."""

    freshness: Freshness
    age: timedelta
    run: LiveRun


@dataclass(frozen=True, slots=True, kw_only=True)
class LiveCallView:
    """What a live update says about one call of a run, with its freshness and age."""

    freshness: Freshness
    age: timedelta
    cancelled: bool
    call: LiveCall | None
    """The live state of the call; none when the run is cancelled."""


def call_view(live: Sourced[LiveRunView], sequence: int) -> Sourced[LiveCallView]:
    """What ``live`` says about the call with stop sequence ``sequence``."""
    if not isinstance(live, Known):
        return live
    view = live.value
    return Known(
        LiveCallView(
            freshness=view.freshness,
            age=view.age,
            cancelled=view.run.cancelled,
            call=view.run.at(sequence),
        ),
        live.provenance,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class FeedStatus:
    """A configured feed, with the freshness and age of its kept feed when answered."""

    report: FeedReport
    freshness: Freshness | None
    age: timedelta | None


class LiveData:
    """The live data the use cases may use: the kept feeds of the configured pollers."""

    def __init__(self, pollers: Iterable[LiveFeedPoller], *, clock: Callable[[], datetime]) -> None:
        """Serve the feeds of ``pollers``, one per timetable."""
        self.pollers = tuple(pollers)
        self._by_timetable = {poller.config.timetable: poller for poller in self.pollers}
        self._clock = clock

    def feeds(self) -> list[FeedStatus]:
        """Every configured feed, ordered by source id."""
        now = self._clock()
        statuses: list[FeedStatus] = []
        for poller in sorted(self.pollers, key=lambda p: p.config.source):
            report = poller.report()
            created = None if report.feed is None else report.feed.created_at
            statuses.append(
                FeedStatus(
                    report=report,
                    freshness=None
                    if created is None
                    else report.config.freshness.freshness(created, now),
                    age=None if created is None else age_of(created, now),
                )
            )
        return statuses

    def of_run(self, run: TrainRun, policy: DisplayPolicy) -> Sourced[LiveRunView]:
        """What the live data say about ``run``, or why they say nothing (module documentation)."""
        timetable = run.provenance.source
        poller = self._by_timetable.get(timetable)
        if poller is None:
            return Unknown(
                f"No live source is configured for timetable {timetable!r}: times are scheduled."
            )
        return self._from(poller.report(), run, policy)

    def _from(
        self, report: FeedReport, run: TrainRun, policy: DisplayPolicy
    ) -> Sourced[LiveRunView]:
        source = report.config.source
        if report.feed is None or report.retrieved_at is None:
            return Unknown(f"{_absence(report)} Times are scheduled.")
        if not policy.allows(source):
            return Unknown(
                f"Withheld: RailSpot may not show data of source {source!r}. Times are scheduled."
            )
        update = report.feed.update_of(run.trip_id, run.service_date)
        if update is None:
            return Unknown(
                f"The live data of {source!r} have no update for this run: times are scheduled, "
                "which does not mean that the run is on time."
            )
        now = self._clock()
        freshness = report.config.freshness.freshness(update.measured_at, now)
        try:
            live = _applied(run, update, freshness, source)
        except DomainError as error:
            return Unknown(
                f"The live update of this run was refused: {error}. Times are scheduled."
            )
        return Known(
            LiveRunView(freshness=freshness, age=age_of(update.measured_at, now), run=live),
            Provenance(
                source=source,
                retrieved_at=report.retrieved_at,
                status=Status.OBSERVED,
                observed_at=update.measured_at,
                valid_until=update.measured_at + report.config.freshness.current_for,
                validation=Validation.UNVERIFIED,
                note=LIVE_NOTE,
            ),
        )


def _applied(run: TrainRun, update: RunUpdate, freshness: Freshness, source: str) -> LiveRun:
    """The live state of ``run`` under ``update``, unless the update is too old to keep.

    Raises:
        DomainError: if the update is too old, or does not fit the run.
    """
    if freshness is Freshness.EXPIRED:
        message = f"it is older than RailSpot may keep data of {source!r}"
        raise DomainError(message)
    return apply_update(run, update)


def _absence(report: FeedReport) -> str:
    """Why a configured feed gives no data now."""
    source = report.config.source
    match report.state:
        case FeedState.NOT_ENABLED:
            return f"The live source {source!r} is not enabled in the source registry."
        case FeedState.REGISTRY_UNAVAILABLE:
            return "The source registry cannot be read, so no live source is read."
        case FeedState.WAITING:
            return f"The live source {source!r} has not been read yet."
        case _:
            failure = "none" if report.last_failure is None else report.last_failure.value
            return f"The live source {source!r} has no valid data (last failure: {failure})."

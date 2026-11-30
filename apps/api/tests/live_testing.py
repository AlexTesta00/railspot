"""Synthetic runs, a fake registry and a fake adapter for the tests of live data.

Every trip and feed built here is synthetic: it exists only in the tests and resembles no
published train.
"""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from hypothesis import strategies as st

from railspot_api.application.errors import UnavailableError
from railspot_api.domain.geo import GeoPoint
from railspot_api.domain.provenance import Provenance, Status
from railspot_api.domain.service_time import ServiceTime
from railspot_api.domain.timetable import Mode, ScheduledStop, ScheduledTrip, TrainRun, run_on
lazy from railspot_api.domain.live import LiveFeed

ROME = ZoneInfo("Europe/Rome")
SERVICE_DATE = date(2026, 12, 1)
TIMETABLE = Provenance(
    source="synthetic-timetable",
    retrieved_at=datetime(2026, 11, 30, 6, tzinfo=UTC),
    status=Status.SCHEDULED,
)


def scheduled_trip(
    legs: list[tuple[int, int]],
    *,
    trip_id: str = "SYN-1",
    number: str = "90001",
    stop_ids: list[str] | None = None,
    start_s: int = 8 * 3_600,
) -> ScheduledTrip:
    """A trip with one stop more than ``legs``, each leg ``(running_s, dwell_s)``.

    The first stop departs at ``start_s`` after the reference instant; stops are numbered 1, 2, ...
    and named ``P1``, ``P2``, ... unless ``stop_ids`` says otherwise.
    """
    ids = stop_ids or [f"P{index}" for index in range(1, len(legs) + 2)]
    stops = [
        ScheduledStop(
            sequence=1,
            stop_id=ids[0],
            stop_name=f"Synthetic {ids[0]}",
            location=GeoPoint(45.0, 9.0),
            arrival=None,
            departure=ServiceTime(start_s),
        )
    ]
    moment = start_s
    for index, (running_s, dwell_s) in enumerate(legs, start=2):
        arrival = moment + running_s
        last = index == len(legs) + 1
        moment = arrival + dwell_s
        stops.append(
            ScheduledStop(
                sequence=index,
                stop_id=ids[index - 1],
                stop_name=f"Synthetic {ids[index - 1]}",
                location=GeoPoint(45.0, 9.0 + index / 100),
                arrival=ServiceTime(arrival),
                departure=None if last else ServiceTime(moment),
            )
        )
    return ScheduledTrip(
        trip_id=trip_id,
        operator="Synthetic Rail",
        numbers=(number,),
        mode=Mode.RAIL,
        route=None,
        headsign=None,
        stops=tuple(stops),
    )


def scheduled_run(
    legs: list[tuple[int, int]],
    *,
    trip_id: str = "SYN-1",
    stop_ids: list[str] | None = None,
) -> TrainRun:
    """The run of :func:`scheduled_trip` on :data:`SERVICE_DATE`."""
    trip = scheduled_trip(legs, trip_id=trip_id, stop_ids=stop_ids)
    return run_on(trip, SERVICE_DATE, ROME, TIMETABLE)


def runs() -> st.SearchStrategy[TrainRun]:
    """Runs of 2 to 12 stops, with legs of 1 to 30 minutes and dwells of 0 to 5 minutes."""
    legs = st.lists(st.tuples(st.integers(60, 1_800), st.integers(0, 300)), min_size=1, max_size=11)
    return legs.map(scheduled_run)


class Clock:
    """A clock the tests move by hand."""

    def __init__(self, now: datetime) -> None:
        """Start at ``now``."""
        self.now = now

    def __call__(self) -> datetime:
        """The current instant."""
        return self.now


class Registry:
    """A source registry that enables one live source, or not, or cannot be read."""

    def __init__(self, source: str, *, enabled: bool = True, readable: bool = True) -> None:
        """Enable ``source`` when ``enabled``; fail every check unless ``readable``."""
        self.source = source
        self.is_enabled = enabled
        self.readable = readable

    async def enabled(self, source_id: str) -> bool:
        """Whether ``source_id`` is the enabled live source."""
        if not self.readable:
            message = "the database is unavailable"
            raise UnavailableError(message)
        return self.is_enabled and source_id == self.source


class Reader:
    """An adapter that returns or raises the outcomes it is given, in order."""

    def __init__(self, *outcomes: LiveFeed | Exception) -> None:
        """Give ``outcomes`` one read at a time."""
        self.outcomes = list(outcomes)
        self.reads = 0

    async def read(self) -> LiveFeed:
        """The next outcome."""
        self.reads += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


async def never(_: float) -> None:
    """A sleep that must not happen: the tests poll by hand."""
    raise AssertionError

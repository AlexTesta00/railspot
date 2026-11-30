"""Synthetic runs for the tests of live updates.

Every trip built here is synthetic: it exists only in the tests and resembles no published train.
"""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from hypothesis import strategies as st

from railspot_api.domain.geo import GeoPoint
from railspot_api.domain.provenance import Provenance, Status
from railspot_api.domain.service_time import ServiceTime
from railspot_api.domain.timetable import Mode, ScheduledStop, ScheduledTrip, TrainRun, run_on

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

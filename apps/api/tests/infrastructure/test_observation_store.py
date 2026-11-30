"""Passenger observations in a real PostgreSQL/PostGIS database (skipped without one)."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
lazy from sqlalchemy.ext.asyncio import AsyncEngine

from railspot_api.domain.observations import (
    CoachPosition,
    FrontOfTrain,
    NumberedCoach,
    Observation,
    ObservedRun,
)
from railspot_api.infrastructure.observation_store import SqlObservationStore
from railspot_api.infrastructure.schema import passenger_observations

pytestmark = pytest.mark.anyio

RUN = ObservedRun(
    timetable="synthetic-timetable", trip_id="SYN-1", service_date=date(2026, 12, 1), number="90001"
)


def _report(received_at: datetime, position: CoachPosition | None = None) -> Observation:
    return Observation(
        id=uuid4(),
        station_id="alfa",
        run=RUN,
        track="1 Est",
        position=position,
        received_at=received_at,
        notice="2026-11-30",
    )


async def test_reports_are_stored_and_deleted_once_their_twelve_months_end(
    database_engine: AsyncEngine,
) -> None:
    store = SqlObservationStore(database_engine)
    old = _report(datetime(2025, 11, 30, 8, 15, 59, tzinfo=UTC))
    front = _report(datetime(2026, 11, 30, 8, 15, tzinfo=UTC), CoachPosition(FrontOfTrain(), "C"))
    coach = _report(datetime(2026, 11, 30, 8, 16, tzinfo=UTC), CoachPosition(NumberedCoach(7), "D"))
    for report in (old, front, coach):
        await store.add(report)

    assert await store.purge(old.kept_until - timedelta(minutes=1)) == 0
    assert await store.purge(old.kept_until) == 1

    async with database_engine.connect() as connection:
        rows = (await connection.execute(select(passenger_observations))).mappings().all()
    assert sorted(
        (row["kind"], row["train_part"], row["coach_number"], row["sector"]) for row in rows
    ) == [("coach-position", "coach", 7, "D"), ("coach-position", "front", None, "C")]
    assert {row["received_at"] for row in rows} == {front.received_at, coach.received_at}
    assert {row["kept_until"].year for row in rows} == {2027}


@pytest.mark.parametrize(
    "values",
    [
        "'platform', 'front', NULL, 'C'",
        "'coach-position', NULL, NULL, NULL",
        "'coach-position', 'coach', NULL, 'C'",
        "'coach-position', 'front', 3, 'C'",
        "'coach-position', 'front', NULL, 'cc'",
    ],
    ids=[
        "platform-with-position",
        "position-missing",
        "coach-without-number",
        "front-with-number",
        "sector",
    ],
)
async def test_the_table_refuses_inconsistent_reports(
    database_engine: AsyncEngine, values: str
) -> None:
    statement = f"""
        INSERT INTO passenger_observations (id, kind, train_part, coach_number, sector, station_id,
            timetable, trip_id, service_date, train_number, track, received_at, kept_until, notice)
        VALUES (gen_random_uuid(), {values}, 'alfa', 't', 'T', '2026-12-01', '1', '1',
            '2026-12-01T08:00:00Z', '2027-12-01T08:00:00Z', '2026-11-30')
    """  # noqa: S608 # Constant test values, not user input.
    with pytest.raises(IntegrityError):
        async with database_engine.begin() as connection:
            await connection.execute(text(statement))


async def test_a_report_keeps_only_its_minute(database_engine: AsyncEngine) -> None:
    statement = """
        INSERT INTO passenger_observations (id, kind, station_id, timetable, trip_id, service_date,
            train_number, track, received_at, kept_until, notice)
        VALUES (gen_random_uuid(), 'platform', 'alfa', 't', 'T', '2026-12-01', '1', '1',
            '2026-12-01T08:00:30Z', '2027-12-01T08:00:00Z', '2026-11-30')
    """
    with pytest.raises(IntegrityError):
        async with database_engine.begin() as connection:
            await connection.execute(text(statement))

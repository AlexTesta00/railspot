"""Keeps the anonymous passenger observations in PostgreSQL (migration 0005)."""

lazy from datetime import datetime

from sqlalchemy import delete, insert
lazy from sqlalchemy.ext.asyncio import AsyncEngine

from railspot_api.domain.observations import NumberedCoach
from railspot_api.infrastructure.database import database_errors
from railspot_api.infrastructure.schema import passenger_observations
lazy from railspot_api.domain.observations import Observation


class SqlObservationStore:
    """Adds reports and deletes those whose retention has ended."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Write through ``engine``."""
        self._engine = engine

    async def add(self, observation: Observation) -> None:
        """Store ``observation``.

        Raises:
            UnavailableError: if the database cannot be reached.
        """
        position = observation.position
        part = None if position is None else position.part
        statement = insert(passenger_observations).values(
            id=observation.id,
            kind=observation.kind.value,
            station_id=observation.station_id,
            timetable=observation.run.timetable,
            trip_id=observation.run.trip_id,
            service_date=observation.run.service_date,
            train_number=observation.run.number,
            track=observation.track,
            train_part=None
            if part is None
            else ("coach" if isinstance(part, NumberedCoach) else "front"),
            coach_number=part.number if isinstance(part, NumberedCoach) else None,
            sector=None if position is None else position.sector,
            received_at=observation.received_at,
            kept_until=observation.kept_until,
            notice=observation.notice,
        )
        with database_errors():
            async with self._engine.begin() as connection:
                await connection.execute(statement)

    async def purge(self, now: datetime) -> int:
        """Delete every report whose retention ended by ``now``; the number deleted.

        Raises:
            UnavailableError: if the database cannot be reached.
        """
        statement = delete(passenger_observations).where(passenger_observations.c.kept_until <= now)
        with database_errors():
            async with self._engine.begin() as connection:
                result = await connection.execute(statement)
        return result.rowcount

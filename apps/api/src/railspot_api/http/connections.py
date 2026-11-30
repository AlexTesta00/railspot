"""Connections at a station between runs, on fresh live times where known (ADR-0016)."""

from typing import Annotated
lazy from datetime import date

from fastapi import APIRouter, Query

from railspot_api.application.connections import MAX_WINDOW_MINUTES
from railspot_api.application.errors import InvalidQueryError
from railspot_api.domain.errors import DomainError
from railspot_api.domain.timetable import normalise_train_number
from railspot_api.http.errors import INVALID, NOT_FOUND, UNAVAILABLE
from railspot_api.http.schemas import ConnectionList
from railspot_api.http.stations import STATION_ID
lazy from railspot_api.application.connections import ConnectionQueries

DEFAULT_WINDOW_MINUTES = 60


def build_connection_router(queries: ConnectionQueries) -> APIRouter:
    """Create the connection resource."""
    router = APIRouter(prefix="/api/v1", tags=["transfer"])

    @router.get(
        "/connections",
        summary="Departures that follow a run's arrival at a station",
        responses=INVALID | NOT_FOUND | UNAVAILABLE,
    )
    async def find_connections(
        number: Annotated[str, Query(min_length=1, max_length=12, description="Public number.")],
        service_date: Annotated[
            date, Query(description="Service date in the operator's time zone (YYYY-MM-DD).")
        ],
        station_id: Annotated[str, Query(pattern=STATION_ID, description="Catalogue station.")],
        window_minutes: Annotated[
            int, Query(ge=1, le=MAX_WINDOW_MINUTES, description="How long after the arrival.")
        ] = DEFAULT_WINDOW_MINUTES,
    ) -> ConnectionList:
        """Each departure in the window: its windows, the times they use, walk, margin and state."""
        try:
            canonical = normalise_train_number(number)
        except DomainError as error:
            raise InvalidQueryError(str(error)) from error
        return ConnectionList.of(
            await queries.connections(canonical, service_date, station_id, window_minutes)
        )

    return router

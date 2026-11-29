"""Coach positions at a stop of a train run (ADR-0014)."""

from typing import Annotated
lazy from datetime import date

from fastapi import APIRouter, Query

from railspot_api.application.errors import InvalidQueryError
from railspot_api.domain.errors import DomainError
from railspot_api.domain.timetable import normalise_train_number
from railspot_api.http.errors import INVALID, UNAVAILABLE
from railspot_api.http.schemas import CoachPositionList
lazy from railspot_api.application.coach_positions import CoachPositionQueries


def build_coach_position_router(queries: CoachPositionQueries) -> APIRouter:
    """Create the coach-position resource."""
    router = APIRouter(prefix="/api/v1", tags=["prediction"])

    @router.get(
        "/coach-positions",
        summary="Where the coaches of a train will be along the platform at a stop",
        responses=INVALID | UNAVAILABLE,
    )
    async def find_coach_positions(
        number: Annotated[str, Query(min_length=1, max_length=12, description="Public number.")],
        service_date: Annotated[
            date, Query(description="Service date in the operator's time zone (YYYY-MM-DD).")
        ],
        stop_id: Annotated[
            str,
            Query(
                min_length=1,
                max_length=64,
                description="Id of the stop, as given in the calls of the train runs.",
            ),
        ],
    ) -> CoachPositionList:
        """Coach positions of every run of ``number`` on ``service_date`` at ``stop_id``.

        Each result holds the positions computed by RailSpot, or why they cannot be computed.
        """
        try:
            canonical = normalise_train_number(number)
        except DomainError as error:
            raise InvalidQueryError(str(error)) from error
        return CoachPositionList.of(await queries.coach_positions(canonical, service_date, stop_id))

    return router

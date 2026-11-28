"""Train-run lookup by public number and service date."""

from typing import Annotated
lazy from datetime import date

from fastapi import APIRouter, Query

from railspot_api.application.errors import InvalidQueryError
from railspot_api.domain.errors import DomainError
from railspot_api.domain.timetable import normalise_train_number
from railspot_api.http.errors import INVALID, UNAVAILABLE
from railspot_api.http.schemas import TrainRunList
lazy from railspot_api.application.timetable import TimetableQueries


def build_train_run_router(timetable: TimetableQueries) -> APIRouter:
    """Create the train-run resource."""
    router = APIRouter(prefix="/api/v1", tags=["timetable"])

    @router.get(
        "/train-runs",
        summary="Scheduled runs of a train number on a service date",
        responses=INVALID | UNAVAILABLE,
    )
    async def find_train_runs(
        number: Annotated[str, Query(min_length=1, max_length=12, description="Public number.")],
        service_date: Annotated[
            date, Query(description="Service date in the operator's time zone (YYYY-MM-DD).")
        ],
    ) -> TrainRunList:
        """Every scheduled run with ``number`` on ``service_date`` in the imported timetables."""
        try:
            canonical = normalise_train_number(number)
        except DomainError as error:
            raise InvalidQueryError(str(error)) from error
        return TrainRunList.of(await timetable.train_runs(canonical, service_date))

    return router

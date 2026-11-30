"""Anonymous reports of passengers at a station (Sprint 9)."""

from http import HTTPStatus
lazy from collections.abc import Callable

from fastapi import APIRouter, Request

from railspot_api.application.errors import InvalidQueryError
from railspot_api.application.observations import Report
from railspot_api.domain.errors import DomainError
from railspot_api.domain.observations import CoachPosition, FrontOfTrain, NumberedCoach
from railspot_api.http.errors import INVALID, NOT_FOUND, RATE_LIMITED, UNAVAILABLE, RateLimitedError
from railspot_api.http.schemas import ObservationReportModel, RecordedObservationModel
lazy from railspot_api.application.observations import Observations
lazy from railspot_api.domain.observations import TrainPart
lazy from railspot_api.http.rate_limit import RateLimiter

UNKNOWN_CLIENT = "unknown"


def build_observation_router(
    observations: Observations,
    *,
    limiter: RateLimiter,
    client_address: Callable[[Request], str],
) -> APIRouter:
    """Create the resource that receives reports."""
    router = APIRouter(prefix="/api/v1", tags=["observations"])

    @router.post(
        "/observations",
        status_code=HTTPStatus.CREATED,
        summary="Report anonymously what a passenger sees at a station",
        responses=INVALID | NOT_FOUND | RATE_LIMITED | UNAVAILABLE,
    )
    async def report_observation(
        report: ObservationReportModel, request: Request
    ) -> RecordedObservationModel:
        """Keep a report about the run of the train due at the station around now, for 12 months.

        Nothing about the person is kept; the client address only counts reports, in memory.
        """
        wait = limiter.wait(client_address(request))
        if wait > 0:
            raise RateLimitedError(wait)
        try:
            recorded = await observations.report(
                Report(
                    station_id=report.station_id,
                    number=report.train_number,
                    track=report.track,
                    position=_position(report),
                    notice=report.notice,
                )
            )
        except DomainError as error:
            raise InvalidQueryError(str(error)) from error
        return RecordedObservationModel.of(recorded)

    return router


def _position(report: ObservationReportModel) -> CoachPosition | None:
    """The coach position of a report, if it states one.

    Raises:
        DomainError: if the sector is not a letter.
    """
    if report.sector is None:
        return None
    part: TrainPart = FrontOfTrain() if report.coach is None else NumberedCoach(report.coach)
    return CoachPosition(part, report.sector)


def address_from(header: str | None) -> Callable[[Request], str]:
    """How to read the client address: from ``header`` when a trusted proxy sets it, else the peer.

    A missing or empty header counts as one unknown client: requests are never left unlimited.
    """

    def address(request: Request) -> str:
        if header is not None:
            return request.headers.get(header, "").strip() or UNKNOWN_CLIENT
        return UNKNOWN_CLIENT if request.client is None else request.client.host

    return address

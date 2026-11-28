"""Readiness probe: can this process serve database-backed resources right now?"""

from http import HTTPStatus
from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict, Field

from railspot_api.application.status import DependencyState
lazy from railspot_api.application.status import ReadinessCheck


class ReadinessStatus(BaseModel):
    """Readiness of the API process and of its database."""

    model_config = ConfigDict(frozen=True)

    status: Literal["ready", "unavailable"] = Field(
        description="`ready` when every dependency can serve requests."
    )
    database: DependencyState = Field(description="State of the database.")


def build_readiness_router(*, check: ReadinessCheck | None) -> APIRouter:
    """Create the router exposing the readiness probe.

    Args:
        check: Reports the database state; ``None`` when no database is configured.

    Returns:
        A router with the ``GET /ready`` endpoint.
    """
    router = APIRouter(tags=["operations"])

    @router.get(
        "/ready",
        summary="Readiness probe",
        responses={HTTPStatus.SERVICE_UNAVAILABLE.value: {"model": ReadinessStatus}},
    )
    async def get_readiness(response: Response) -> ReadinessStatus:
        """Report whether the database is configured, reachable and migrated (503 otherwise)."""
        state = DependencyState.NOT_CONFIGURED if check is None else await check()
        if state is not DependencyState.READY:
            response.status_code = HTTPStatus.SERVICE_UNAVAILABLE
        return ReadinessStatus(
            status="ready" if state is DependencyState.READY else "unavailable", database=state
        )

    return router

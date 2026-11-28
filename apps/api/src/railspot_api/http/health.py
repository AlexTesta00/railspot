"""Operational endpoints used by load balancers, container runtimes and monitoring."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field


class HealthStatus(BaseModel):
    """Liveness information about the running API process."""

    model_config = ConfigDict(frozen=True)

    status: Literal["ok"] = Field(description="Always `ok` when the process can serve requests.")
    version: str = Field(
        description="Release version of the running build (`unreleased` outside the pipeline).",
    )


def build_health_router(*, release_version: str) -> APIRouter:
    """Create the router exposing the liveness probe.

    Args:
        release_version: Version reported by the probe, taken from the application settings.

    Returns:
        A router with the ``GET /health`` endpoint.
    """
    router = APIRouter(tags=["operations"])

    @router.get("/health", summary="Liveness probe")
    def get_health() -> HealthStatus:
        """Report that the process is alive, together with the running release version."""
        return HealthStatus(status="ok", version=release_version)

    return router

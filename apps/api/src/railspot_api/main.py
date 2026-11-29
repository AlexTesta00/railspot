"""Application factory for the RailSpot HTTP API.

Run it with ``uvicorn railspot_api.main:app_factory --factory``: importing this module has no
side effects, and tests build isolated applications through :func:`create_app`.
"""

import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from functools import partial
lazy from collections.abc import AsyncIterator

from fastapi import FastAPI
lazy from fastapi.routing import APIRoute

from railspot_api.application.catalogue import Catalogue
from railspot_api.application.coach_positions import CoachPositionQueries, UncoveredStopInputs
from railspot_api.application.connections import ConnectionQueries
from railspot_api.application.rolling_stock import RollingStockCatalogue
from railspot_api.application.services import Services
from railspot_api.application.station_layout import StationLayouts
from railspot_api.application.timetable import TimetableQueries
from railspot_api.application.walking_speeds import WALKING_SPEEDS
from railspot_api.http.coach_positions import build_coach_position_router
from railspot_api.http.connections import build_connection_router
from railspot_api.http.errors import install_error_handlers
from railspot_api.http.health import build_health_router
from railspot_api.http.readiness import build_readiness_router
from railspot_api.http.rolling_stock import build_rolling_stock_router
from railspot_api.http.station_layout import build_station_layout_router
from railspot_api.http.stations import build_station_router
from railspot_api.http.train_runs import build_train_run_router
from railspot_api.infrastructure.database import Database, expected_revision
from railspot_api.infrastructure.repositories import (
    SqlCoverageRepository,
    SqlRollingStockRepository,
    SqlSourceRepository,
    SqlStationLayoutRepository,
    SqlStationRepository,
    SqlTimetableRepository,
    UnconfiguredDatabase,
)
from railspot_api.logging_setup import configure_logging
from railspot_api.settings import Settings

logger = logging.getLogger(__name__)

API_TITLE = "RailSpot API"
# Version label of the HTTP contract (the REST resources live under /api/v1). Changes within v1
# must stay backward compatible; the release version of the build is reported by /health.
API_VERSION = "v1"


def _operation_id(route: APIRoute) -> str:
    """Use the endpoint function name as OpenAPI ``operationId`` (stable generated client names)."""
    return route.name


def create_app(settings: Settings, *, services: Services | None = None) -> FastAPI:
    """Build a FastAPI application from explicit settings.

    Args:
        settings: Configuration of the application instance.
        services: Use cases to serve; built on the configured database when omitted (tests pass
            their own).

    Returns:
        The configured FastAPI application.
    """
    database = _database(settings)
    served = services or _services(database)
    revision = expected_revision()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            if database is not None:
                await database.dispose()

    docs_enabled = settings.api_docs_enabled
    app = FastAPI(
        title=API_TITLE,
        version=API_VERSION,
        description="Passenger-facing railway navigation and prediction services.",
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
        generate_unique_id_function=_operation_id,
        lifespan=lifespan,
    )
    app.include_router(build_health_router(release_version=settings.release_version))
    app.include_router(
        build_readiness_router(
            check=None if database is None else partial(database.state, revision)
        )
    )
    app.include_router(build_station_router(served.catalogue))
    app.include_router(build_train_run_router(served.timetable))
    app.include_router(build_rolling_stock_router(served.rolling_stock))
    app.include_router(build_coach_position_router(served.coach_positions))
    app.include_router(build_station_layout_router(served.station_layouts))
    app.include_router(build_connection_router(served.connections))
    install_error_handlers(app)
    return app


def _services(database: Database | None) -> Services:
    """The use cases over the database, or over a stand-in that reports it missing."""
    if database is None:
        missing = UnconfiguredDatabase()
        timetable = TimetableQueries(missing, missing)
        return Services(
            catalogue=Catalogue(missing, missing, missing),
            timetable=timetable,
            rolling_stock=RollingStockCatalogue(missing, missing),
            coach_positions=CoachPositionQueries(timetable, UncoveredStopInputs(), missing, _now),
            station_layouts=StationLayouts(missing, missing, missing),
            connections=ConnectionQueries(
                runs=timetable,
                timetables=missing,
                stations=missing,
                layouts=missing,
                sources=missing,
                speeds=WALKING_SPEEDS,
                clock=_now,
            ),
        )
    engine = database.engine
    sources = SqlSourceRepository(engine)
    timetable = TimetableQueries(SqlTimetableRepository(engine), sources)
    return Services(
        catalogue=Catalogue(SqlStationRepository(engine), SqlCoverageRepository(engine), sources),
        timetable=timetable,
        rolling_stock=RollingStockCatalogue(SqlRollingStockRepository(engine), sources),
        coach_positions=CoachPositionQueries(timetable, UncoveredStopInputs(), sources, _now),
        station_layouts=StationLayouts(
            SqlStationRepository(engine), SqlStationLayoutRepository(engine), sources
        ),
        connections=ConnectionQueries(
            runs=timetable,
            timetables=SqlTimetableRepository(engine),
            stations=SqlStationRepository(engine),
            layouts=SqlStationLayoutRepository(engine),
            sources=sources,
            speeds=WALKING_SPEEDS,
            clock=_now,
        ),
    )


def _now() -> datetime:
    """The current UTC time: the instant at which computed values are obtained."""
    return datetime.now(UTC)


def _database(settings: Settings) -> Database | None:
    """The database named by the settings; building it opens no connection."""
    if settings.database_url is None:
        return None
    return Database.connect(
        settings.database_url.get_secret_value(),
        statement_timeout_ms=settings.database_statement_timeout_ms,
    )


def app_factory() -> FastAPI:
    """Build the application from the process environment (entry point for the ASGI server).

    This is the only place that configures process-wide logging, so tests that build
    applications through :func:`create_app` never mutate global state.
    """
    settings = Settings()
    configure_logging(settings.log_level)
    logger.info(
        "RailSpot API configured",
        extra={"environment": settings.environment, "release_version": settings.release_version},
    )
    return create_app(settings)

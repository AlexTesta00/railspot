"""Application factory for the RailSpot HTTP API.

Run it with ``uvicorn railspot_api.main:app_factory --factory``: importing this module has no
side effects, and tests build isolated applications through :func:`create_app`.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from functools import partial
from random import SystemRandom
lazy from collections.abc import AsyncIterator, Coroutine

from fastapi import Depends, FastAPI
lazy from fastapi.routing import APIRoute
lazy from httpx2 import AsyncClient

from railspot_api.application.catalogue import Catalogue
from railspot_api.application.coach_positions import CoachPositionQueries, UncoveredStopInputs
from railspot_api.application.connections import ConnectionQueries
from railspot_api.application.errors import UnavailableError
from railspot_api.application.live import LiveData, LiveFeedConfig, LiveFeedPoller
from railspot_api.application.observations import (
    PURGE_EVERY,
    ObservationRetention,
    Observations,
)
from railspot_api.application.rolling_stock import RollingStockCatalogue
from railspot_api.application.services import Services
from railspot_api.application.station_layout import StationLayouts
from railspot_api.application.timetable import TimetableQueries
from railspot_api.application.walking_speeds import WALKING_SPEEDS
from railspot_api.domain.live import FreshnessPolicy
from railspot_api.http.coach_positions import build_coach_position_router
from railspot_api.http.connections import build_connection_router
from railspot_api.http.errors import RATE_LIMITED, install_error_handlers
from railspot_api.http.health import build_health_router
from railspot_api.http.live_feeds import build_live_feed_router
from railspot_api.http.observations import build_observation_router
from railspot_api.http.rate_limit import (
    SteadyRateLimiter,
    WindowLimiter,
    address_from,
    requests_within,
)
from railspot_api.http.readiness import build_readiness_router
from railspot_api.http.rolling_stock import build_rolling_stock_router
from railspot_api.http.station_layout import build_station_layout_router
from railspot_api.http.stations import build_station_router
from railspot_api.http.train_runs import build_train_run_router
from railspot_api.infrastructure.database import Database, expected_revision
from railspot_api.infrastructure.live_feeds import (
    FeedFetcher,
    FetchLimits,
    GtfsRealtimeReader,
    feed_client,
)
from railspot_api.infrastructure.observation_store import SqlObservationStore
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
lazy from railspot_api.application.live import SourceGate

logger = logging.getLogger(__name__)

API_TITLE = "RailSpot API"
# Version label of the HTTP contract (the REST resources live under /api/v1). Changes within v1
# must stay backward compatible; the release version of the build is reported by /health.
API_VERSION = "v1"
REPORTS_PER_WINDOW = 6
REPORT_WINDOW_S = 600.0
"""At most six reports per client in any ten minutes (D-0061)."""
REQUEST_BURST = 60
REQUESTS_PER_S = 2.0
"""Requests to ``/api/v1`` per client: bursts of up to sixty, then two per second (D-0067)."""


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
    client: AsyncClient | None = None
    if services is None:
        served, client = _services(database, settings)
    else:
        served = services
    revision = expected_revision()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        tasks = [
            _start(poller.run(), f"live-feed {poller.config.source}")
            for poller in served.live.pollers
        ]
        tasks.append(_start(_purge_regularly(served.retention), "observation-purge"))
        try:
            yield
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            if client is not None:
                await client.aclose()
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
    client_address = address_from(settings.client_address_header)
    limit = Depends(
        requests_within(
            SteadyRateLimiter(rate_per_s=REQUESTS_PER_S, burst=REQUEST_BURST), client_address
        )
    )
    resources = (
        build_station_router(served.catalogue),
        build_train_run_router(served.timetable),
        build_rolling_stock_router(served.rolling_stock),
        build_coach_position_router(served.coach_positions),
        build_station_layout_router(served.station_layouts),
        build_connection_router(served.connections),
        build_live_feed_router(served.live),
        build_observation_router(
            served.observations,
            limiter=WindowLimiter(limit=REPORTS_PER_WINDOW, window_s=REPORT_WINDOW_S),
            client_address=client_address,
        ),
    )
    for resource in resources:
        app.include_router(resource, dependencies=[limit], responses=RATE_LIMITED)
    install_error_handlers(app)
    return app


def _services(database: Database | None, settings: Settings) -> tuple[Services, AsyncClient | None]:
    """The use cases over the database, or over a stand-in that reports it missing.

    The HTTP client of the live feeds, if any is configured, is returned to be closed at shutdown.
    """
    if database is None:
        missing = UnconfiguredDatabase()
        live, client = _live(settings, missing)
        timetable = TimetableQueries(missing, missing, live=live)
        services = Services(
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
                live=live,
                speeds=WALKING_SPEEDS,
                clock=_now,
            ),
            live=live,
            observations=Observations(store=missing, runs=timetable, stations=missing, clock=_now),
            retention=ObservationRetention(store=missing, clock=_now),
        )
        return services, client
    engine = database.engine
    sources = SqlSourceRepository(engine)
    live, client = _live(settings, sources)
    timetable = TimetableQueries(SqlTimetableRepository(engine), sources, live=live)
    services = Services(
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
            live=live,
            speeds=WALKING_SPEEDS,
            clock=_now,
        ),
        live=live,
        observations=Observations(
            store=SqlObservationStore(engine),
            runs=timetable,
            stations=SqlStationRepository(engine),
            clock=_now,
        ),
        retention=ObservationRetention(store=SqlObservationStore(engine), clock=_now),
    )
    return services, client


def _live(settings: Settings, gate: SourceGate) -> tuple[LiveData, AsyncClient | None]:
    """A poller per configured live feed, behind the registry ``gate``; none by default."""
    if not settings.live_feeds:
        return LiveData((), clock=_now), None
    limits = FetchLimits()
    client = feed_client(version=settings.release_version, limits=limits)
    random = SystemRandom().random
    pollers = [
        LiveFeedPoller(
            LiveFeedConfig(
                source=feed.source,
                timetable=feed.timetable,
                refresh_every=timedelta(seconds=feed.refresh_every_s),
                freshness=FreshnessPolicy(
                    current_for=timedelta(seconds=feed.current_for_s),
                    kept_for=timedelta(seconds=feed.kept_for_s),
                ),
            ),
            GtfsRealtimeReader(
                FeedFetcher(feed.url, client=client, limits=limits, clock=_now), clock=_now
            ),
            gate,
            clock=_now,
            sleep=asyncio.sleep,
            random=random,
        )
        for feed in settings.live_feeds
    ]
    return LiveData(pollers, clock=_now), client


def _start(job: Coroutine[None, None, None], name: str) -> asyncio.Task[None]:
    """Run ``job`` in the background until shutdown."""
    task = asyncio.create_task(job, name=name)
    task.add_done_callback(_stopped)
    return task


def _stopped(task: asyncio.Task[None]) -> None:
    """Log a background job that ended by itself: jobs run until cancelled, so it is a defect."""
    if not task.cancelled() and (error := task.exception()) is not None:
        logger.error("Background job stopped", exc_info=error, extra={"task": task.get_name()})


async def _purge_regularly(retention: ObservationRetention) -> None:
    """Delete expired passenger observations now and every :data:`PURGE_EVERY` (D-0059)."""
    while True:
        try:
            deleted = await retention.purge()
        except UnavailableError:
            logger.warning("Expired observations not deleted: the database is unavailable")
        else:
            logger.info("Expired observations deleted", extra={"deleted": deleted})
        await asyncio.sleep(PURGE_EVERY.total_seconds())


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

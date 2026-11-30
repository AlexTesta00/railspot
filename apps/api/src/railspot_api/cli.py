"""Command-line operations of the RailSpot API: migrations, data imports, retention and reports.

Run ``railspot-api --help``. The database comes from ``RAILSPOT_DATABASE_URL``. Exit codes: 0 on
success, 1 when the data or the database refuse the operation, 2 on a usage or configuration
error.
"""

import argparse
import asyncio
import sys
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo
lazy from collections.abc import Sequence

from alembic import command
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from railspot_api.application.errors import UnavailableError
from railspot_api.application.map_gaps import MapGapsRefusedError, map_gaps_report
from railspot_api.application.observations import ObservationRetention
from railspot_api.application.station_layout import (
    LAYOUT_SOURCE,
    LayoutImportRefusedError,
    require_layout_importable,
)
from railspot_api.application.timetable_import import (
    TimetableImportRefusedError,
    require_importable,
)
from railspot_api.domain.provenance import Known
from railspot_api.infrastructure.database import Database
from railspot_api.infrastructure.gtfs import GtfsError, read_gtfs
from railspot_api.infrastructure.migrations import alembic_config
from railspot_api.infrastructure.observation_store import SqlObservationStore
from railspot_api.infrastructure.osm import OsmError, read_osm
from railspot_api.infrastructure.osm_store import OsmLayerStore
from railspot_api.infrastructure.reference_files import ReferenceDataError, read_reference_data
from railspot_api.infrastructure.reference_store import ReferenceStore, ReferenceStoreError
from railspot_api.infrastructure.repositories import (
    SqlStationLayoutRepository,
    SqlStationRepository,
)
from railspot_api.infrastructure.timetable_store import SourceReader, TimetableStore
from railspot_api.settings import Settings

# Imports are long bulk operations; API queries keep the short timeout of the settings.
IMPORT_STATEMENT_TIMEOUT_MS = 15 * 60 * 1_000
EXIT_FAILURE = 1
EXIT_USAGE = 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="railspot-api", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="apply the database migrations up to the latest revision")
    reference = commands.add_parser(
        "import-reference",
        help="replace the source registry, station catalogue and coverage register",
    )
    reference.add_argument(
        "--data-root", type=Path, default=Path("data"), help="data directory (default: data)"
    )
    gtfs = commands.add_parser(
        "import-gtfs", help="replace the timetable of an enabled source with a GTFS file"
    )
    gtfs.add_argument("--source", required=True, help="registry id of the source")
    gtfs.add_argument(
        "--retrieved-at",
        required=True,
        type=_utc_instant,
        help="when the file was downloaded, as a UTC timestamp (2026-11-28T22:54:00Z)",
    )
    gtfs.add_argument("file", type=Path, help="GTFS ZIP file")
    osm = commands.add_parser(
        "import-osm",
        help="replace the OpenStreetMap layout of a station with an Overpass extract",
    )
    osm.add_argument("--station", required=True, help="catalogue id of the station")
    osm.add_argument(
        "--retrieved-at",
        required=True,
        type=_utc_instant,
        help="when the extract was downloaded, as a UTC timestamp (2026-11-29T10:02:56Z)",
    )
    osm.add_argument("file", type=Path, help="Overpass JSON extract")
    commands.add_parser(
        "purge-observations",
        help="delete the passenger observations whose twelve months have passed",
    )
    gaps = commands.add_parser(
        "map-gaps",
        help="write a Markdown report of the gaps of imported station maps to standard output",
    )
    gaps.add_argument(
        "--station",
        required=True,
        action="append",
        dest="stations",
        help="catalogue id of a station with an imported layout; repeat it for several",
    )
    return parser


def _utc_instant(text: str) -> datetime:
    """Parse a past UTC timestamp with a Z suffix."""
    if not text.endswith("Z"):
        message = "expected a UTC timestamp with a Z suffix"
        raise argparse.ArgumentTypeError(message)
    try:
        instant = datetime.fromisoformat(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error
    if instant > datetime.now(UTC):
        message = "the download time cannot be in the future"
        raise argparse.ArgumentTypeError(message)
    return instant


async def _import_reference(url: str, data_root: Path) -> str:
    data = read_reference_data(data_root)
    database = Database.connect(url, statement_timeout_ms=IMPORT_STATEMENT_TIMEOUT_MS)
    try:
        summary = await ReferenceStore(database.engine).replace(data)
    finally:
        await database.dispose()
    return (
        f"imported {summary.sources} sources, {summary.stations} stations, "
        f"{summary.coverage_entries} coverage entries and "
        f"{summary.rolling_stock_types} rolling-stock types\n"
    )


async def _import_gtfs(url: str, source_id: str, retrieved_at: datetime, path: Path) -> str:
    feed = read_gtfs(path, source_id)
    timezone = ZoneInfo(feed.agencies[0].timezone)
    database = Database.connect(url, statement_timeout_ms=IMPORT_STATEMENT_TIMEOUT_MS)
    try:
        source = await SourceReader(database.engine).get(source_id)
        require_importable(source_id, source, feed.last_service_date, datetime.now(timezone).date())
        summary = await TimetableStore(database.engine).replace(source_id, feed, retrieved_at)
    finally:
        await database.dispose()
    skipped = (
        f", skipped {feed.skipped_trips} trips without a public number"
        if feed.skipped_trips
        else ""
    )
    return (
        f"imported {summary.trips} trips, {summary.stop_times} stop times and "
        f"{summary.service_dates} service dates for {feed.first_service_date} to "
        f"{feed.last_service_date}{skipped}\n"
    )


async def _import_osm(url: str, station_id: str, retrieved_at: datetime, path: Path) -> str:
    database = Database.connect(url, statement_timeout_ms=IMPORT_STATEMENT_TIMEOUT_MS)
    try:
        station = await SqlStationRepository(database.engine).get(station_id)
        source = await SourceReader(database.engine).get(LAYOUT_SOURCE)
        location = require_layout_importable(station_id, station, source)
        layout = read_osm(path, station_id, location, retrieved_at)
        await OsmLayerStore(database.engine).replace(layout)
    finally:
        await database.dispose()
    sides = sum(isinstance(edge.platform_side, Known) for edge in layout.edges)
    return (
        f"imported the OpenStreetMap layout of {station_id}: {len(layout.edges)} platform edges "
        f"({sides} with the side of the track), {len(layout.graph.arcs)} walkway arcs and "
        f"{len(layout.graph.lifts)} lifts\n"
    )


async def _map_gaps(url: str, station_ids: Sequence[str]) -> str:
    database = Database.connect(url, statement_timeout_ms=IMPORT_STATEMENT_TIMEOUT_MS)
    try:
        return await map_gaps_report(
            station_ids,
            SqlStationRepository(database.engine),
            SqlStationLayoutRepository(database.engine),
        )
    finally:
        await database.dispose()


async def _purge_observations(url: str) -> str:
    database = Database.connect(url, statement_timeout_ms=IMPORT_STATEMENT_TIMEOUT_MS)
    try:
        retention = ObservationRetention(
            store=SqlObservationStore(database.engine), clock=lambda: datetime.now(UTC)
        )
        deleted = await retention.purge()
    finally:
        await database.dispose()
    return f"deleted {deleted} expired passenger observations\n"


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command and return the process exit code.

    Args:
        argv: Command line arguments; defaults to ``sys.argv[1:]``.
    """
    arguments = _parser().parse_args(argv)
    try:
        settings = Settings()
    except ValidationError as error:
        sys.stderr.write(f"invalid configuration: {error}\n")
        return EXIT_USAGE
    if settings.database_url is None:
        sys.stderr.write("RAILSPOT_DATABASE_URL is not set\n")
        return EXIT_USAGE
    url = settings.database_url.get_secret_value()
    try:
        match arguments.command:
            case "migrate":
                command.upgrade(alembic_config(url), "head")
                report = "database migrated to the latest revision\n"
            case "import-reference":
                report = asyncio.run(_import_reference(url, arguments.data_root))
            case "import-osm":
                report = asyncio.run(
                    _import_osm(url, arguments.station, arguments.retrieved_at, arguments.file)
                )
            case "purge-observations":
                report = asyncio.run(_purge_observations(url))
            case "map-gaps":
                report = asyncio.run(_map_gaps(url, arguments.stations))
            case _:
                report = asyncio.run(
                    _import_gtfs(url, arguments.source, arguments.retrieved_at, arguments.file)
                )
    except (
        ReferenceDataError,
        ReferenceStoreError,
        GtfsError,
        TimetableImportRefusedError,
        OsmError,
        LayoutImportRefusedError,
        MapGapsRefusedError,
        UnavailableError,
    ) as error:
        sys.stderr.write(f"{error}\n")
        return EXIT_FAILURE
    except (SQLAlchemyError, OSError) as error:
        sys.stderr.write(f"database error: {type(error).__name__}: {error}\n")
        return EXIT_FAILURE
    sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Command-line operations of the RailSpot API: migrations and data imports.

Run ``railspot-api --help``. The database comes from ``RAILSPOT_DATABASE_URL``. Exit codes: 0 on
success, 1 when the data or the database refuse the operation, 2 on a usage or configuration
error.
"""

import argparse
import asyncio
import sys
from pathlib import Path
lazy from collections.abc import Sequence

from alembic import command
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from railspot_api.infrastructure.database import Database
from railspot_api.infrastructure.migrations import alembic_config
from railspot_api.infrastructure.reference_files import ReferenceDataError, read_reference_data
from railspot_api.infrastructure.reference_store import ReferenceStore, ReferenceStoreError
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
    return parser


async def _import_reference(url: str, data_root: Path) -> str:
    data = read_reference_data(data_root)
    database = Database.connect(url, statement_timeout_ms=IMPORT_STATEMENT_TIMEOUT_MS)
    try:
        summary = await ReferenceStore(database.engine).replace(data)
    finally:
        await database.dispose()
    return (
        f"imported {summary.sources} sources, {summary.stations} stations and "
        f"{summary.coverage_entries} coverage entries\n"
    )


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
        if arguments.command == "migrate":
            command.upgrade(alembic_config(url), "head")
            report = "database migrated to the latest revision\n"
        else:
            report = asyncio.run(_import_reference(url, arguments.data_root))
    except (ReferenceDataError, ReferenceStoreError) as error:
        sys.stderr.write(f"{error}\n")
        return EXIT_FAILURE
    except (SQLAlchemyError, OSError) as error:
        sys.stderr.write(f"database error: {type(error).__name__}: {error}\n")
        return EXIT_FAILURE
    sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

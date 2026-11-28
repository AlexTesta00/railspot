"""Render the OpenAPI document of the RailSpot API.

The committed document (``apps/api/openapi.json``) is the HTTP contract shared with the generated
TypeScript client and, later, with mobile and partner integrations. Regenerate it with
``pnpm api:generate`` after changing an endpoint: the contract test fails while it is stale.
"""

import argparse
import json
from pathlib import Path
lazy from collections.abc import Sequence

from railspot_api.main import create_app
from railspot_api.settings import Settings


def render_openapi_document() -> str:
    """Return the OpenAPI document as deterministic, newline-terminated JSON."""
    settings = Settings(environment="test", log_level="INFO", release_version="unreleased")
    return json.dumps(create_app(settings).openapi(), indent=2, ensure_ascii=False) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    """Write the OpenAPI document to the file given on the command line.

    Args:
        argv: Command line arguments; defaults to ``sys.argv[1:]``.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description="Write the RailSpot API OpenAPI document.")
    parser.add_argument("output", type=Path, help="destination JSON file")
    output: Path = parser.parse_args(argv).output
    output.write_text(render_openapi_document(), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

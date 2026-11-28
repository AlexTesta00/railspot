"""Validate the repository data files against the JSON Schemas they declare.

Every JSON document under ``data/`` (schemas excluded) declares its schema with a ``$schema`` member
holding a path relative to the document, for example ``"../schemas/station.schema.json"``. Schemas
are identified by their path and reference each other with relative ``$ref`` values, so editors
can resolve them too.

Schema validation is followed by cross-file checks that JSON Schema cannot express:

- a string under a ``source`` key, or inside a ``sources`` list, must be the id of a source in
  ``reference/sources.json``;
- a string under a ``station`` key must be the id of a station in ``reference/stations.json``;
- ids are unique within the source registry and the station catalogue, and each station has at
  most one coverage entry per dimension;
- a string under a ``study`` or ``documentation`` key is a ``path#anchor`` link, relative to the
  repository root (the parent of the data directory), that must name a heading of that Markdown
  file, using GitHub's anchors; the registry and the documents it summarises cannot drift apart
  silently.

Run it with ``uv run python -m railspot_tools.data_validation`` (``pnpm data:validate``).
"""

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any
lazy from collections.abc import Iterator, Sequence

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
lazy from jsonschema.exceptions import ValidationError

SCHEMA_DIRECTORY = "schemas"
SOURCE_REGISTRY = Path("reference/sources.json")
STATION_CATALOGUE = Path("reference/stations.json")
COVERAGE_SCHEMA = "coverage.schema.json"
# Keys whose string value links a Markdown heading (`path#anchor`, relative to the repository).
DOCUMENT_LINK_KEYS = frozenset({"documentation", "study"})
_HEADING = re.compile(r"^#{1,6}\s+(?P<title>.+?)\s*#*\s*$")
_NOT_IN_ANCHOR = re.compile(r"[^\w\- ]")


@dataclass(frozen=True)
class ValidationIssue:
    """A problem found in one data file."""

    path: Path
    message: str

    def __str__(self) -> str:
        """Render the issue as ``path: message`` with a portable path."""
        return f"{self.path.as_posix()}: {self.message}"


def _load_json(path: Path) -> Any:  # noqa: ANN401 # JSON documents have no static shape.
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _schema_root(data_root: Path) -> Path:
    return data_root / SCHEMA_DIRECTORY


def _schema_registry(data_root: Path) -> Registry[Any]:
    """Register every schema under its file URI, against which relative ``$ref`` resolve."""
    return Registry().with_resources(
        (
            path.resolve().as_uri(),
            Resource.from_contents(_load_json(path), default_specification=DRAFT202012),
        )
        for path in sorted(_schema_root(data_root).glob("*.schema.json"))
    )


def iter_documents(data_root: Path) -> Iterator[Path]:
    """Yield every JSON data document under ``data_root`` in a stable order, schemas excluded."""
    schema_root = _schema_root(data_root)
    for path in sorted(data_root.rglob("*.json")):
        if schema_root not in path.parents:
            yield path


def validate_schemas(data_root: Path) -> list[ValidationIssue]:
    """Check every schema file against the JSON Schema 2020-12 meta-schema."""
    issues: list[ValidationIssue] = []
    for path in sorted(_schema_root(data_root).glob("*.json")):
        relative = path.relative_to(data_root)
        if not path.name.endswith(".schema.json"):
            issues.append(ValidationIssue(relative, "schema files must end with .schema.json"))
            continue
        try:
            Draft202012Validator.check_schema(_load_json(path))
        except json.JSONDecodeError as error:
            issues.append(ValidationIssue(relative, f"invalid JSON: {error}"))
        except SchemaError as error:
            issues.append(ValidationIssue(relative, f"invalid schema: {error.message}"))
    return issues


def _pointer(error: ValidationError) -> str:
    return "/" + "/".join(str(part) for part in error.absolute_path)


def validate_document(
    path: Path, data_root: Path, registry: Registry[Any]
) -> list[ValidationIssue]:
    """Validate one data document against the schema named by its ``$schema`` member."""
    relative = path.relative_to(data_root)
    try:
        document = _load_json(path)
    except json.JSONDecodeError as error:
        return [ValidationIssue(relative, f"invalid JSON: {error}")]
    declared = document.get("$schema") if isinstance(document, dict) else None
    if not isinstance(declared, str):
        return [ValidationIssue(relative, "missing `$schema` member with the path of its schema")]
    schema_path = (path.parent / declared).resolve()
    if schema_path.parent != _schema_root(data_root).resolve() or not schema_path.is_file():
        return [ValidationIssue(relative, f"unknown schema {declared!r}")]
    validator = Draft202012Validator(
        {"$ref": schema_path.as_uri()},
        registry=registry,
        format_checker=FormatChecker(),
    )
    errors = sorted(validator.iter_errors(document), key=_pointer)
    return [ValidationIssue(relative, f"{_pointer(error)}: {error.message}") for error in errors]


def _walk(node: Any) -> Iterator[tuple[str, Any]]:  # noqa: ANN401 # JSON documents have no static shape.
    """Yield every ``(key, value)`` pair of every object nested in a JSON value."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield key, value
            yield from _walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item)


def _ids(document: Any, collection: str) -> list[str]:  # noqa: ANN401 # JSON documents have no static shape.
    items = document.get(collection, []) if isinstance(document, dict) else []
    return [
        item["id"] for item in items if isinstance(item, dict) and isinstance(item.get("id"), str)
    ]


def _load_ids(
    data_root: Path, relative: Path, collection: str
) -> tuple[list[str], list[ValidationIssue]]:
    path = data_root / relative
    if not path.is_file():
        return [], []
    ids = _ids(_load_json(path), collection)
    duplicates = sorted(identifier for identifier, count in Counter(ids).items() if count > 1)
    return ids, [
        ValidationIssue(relative, f"duplicate id {identifier!r}") for identifier in duplicates
    ]


def _anchors(markdown: Path) -> set[str]:
    """Anchors GitHub derives from the headings of a Markdown file (duplicates ignored)."""
    titles = (
        match["title"]
        for line in markdown.read_text(encoding="utf-8").splitlines()
        if (match := _HEADING.match(line))
    )
    return {_NOT_IN_ANCHOR.sub("", title.lower()).replace(" ", "-") for title in titles}


def _links_to_heading(link: str, repository: Path, headings: dict[Path, set[str]]) -> bool:
    """Whether ``path#anchor``, relative to the repository root, names a heading of that file."""
    document, _, anchor = link.partition("#")
    path = repository / document
    if path not in headings:
        headings[path] = _anchors(path) if path.is_file() else set()
    return anchor in headings[path]


def check_references(data_root: Path) -> list[ValidationIssue]:
    """Check references between files, id uniqueness and coverage entry uniqueness."""
    source_ids, issues = _load_ids(data_root, SOURCE_REGISTRY, "sources")
    station_ids, station_issues = _load_ids(data_root, STATION_CATALOGUE, "stations")
    issues += station_issues
    known_sources, known_stations = set(source_ids), set(station_ids)
    repository = data_root.resolve().parent
    headings: dict[Path, set[str]] = {}
    for path in iter_documents(data_root):
        relative = path.relative_to(data_root)
        document = _load_json(path)
        for key, value in _walk(document):
            references: list[tuple[str, set[str], Path]] = []
            if key == "source" and isinstance(value, str):
                references.append((value, known_sources, SOURCE_REGISTRY))
            elif key == "sources" and isinstance(value, list):
                references += [
                    (item, known_sources, SOURCE_REGISTRY)
                    for item in value
                    if isinstance(item, str)
                ]
            elif key == "station" and isinstance(value, str):
                references.append((value, known_stations, STATION_CATALOGUE))
            issues += [
                ValidationIssue(
                    relative,
                    f"unknown {key.removesuffix('s')} {reference!r} (not in {where.as_posix()})",
                )
                for reference, known, where in references
                if reference not in known
            ]
            if (
                key in DOCUMENT_LINK_KEYS
                and isinstance(value, str)
                and not _links_to_heading(value, repository, headings)
            ):
                issues.append(ValidationIssue(relative, f"{key} link {value!r} matches no heading"))
        if Path(document.get("$schema", "")).name == COVERAGE_SCHEMA:
            pairs = Counter((entry["station"], entry["dimension"]) for entry in document["entries"])
            issues += [
                ValidationIssue(
                    relative, f"duplicate coverage entry for {station!r} / {dimension!r}"
                )
                for (station, dimension), count in sorted(pairs.items())
                if count > 1
            ]
    return issues


def validate_repository(data_root: Path) -> list[ValidationIssue]:
    """Validate the schemas, every data document, and then the cross-file references."""
    issues = validate_schemas(data_root)
    if issues:
        return issues
    registry = _schema_registry(data_root)
    for path in iter_documents(data_root):
        issues += validate_document(path, data_root, registry)
    return issues or check_references(data_root)


def main(argv: Sequence[str] | None = None) -> int:
    """Validate the data directory and report every issue on standard error.

    Args:
        argv: Command line arguments; defaults to ``sys.argv[1:]``.

    Returns:
        ``0`` when every data file is valid, ``1`` otherwise.
    """
    parser = argparse.ArgumentParser(
        description="Validate RailSpot data files against their schemas."
    )
    parser.add_argument("--data-root", type=Path, default=Path("data"), help="data directory")
    data_root: Path = parser.parse_args(argv).data_root
    issues = validate_repository(data_root)
    for issue in issues:
        sys.stderr.write(f"{issue}\n")
    if issues:
        return 1
    count = sum(1 for _ in iter_documents(data_root))
    sys.stdout.write(f"{count} data file(s) valid against their schemas\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Check that every third-party dependency uses a licence allowed by the RailSpot policy.

JavaScript licences come from ``pnpm licenses list --json --recursive`` (every workspace package,
not only the root's); Python licences from the metadata of
the distributions installed in the current environment: the PEP 639 ``License-Expression`` first,
then a short ``License`` field, then the trove classifiers. SPDX expressions are evaluated with
their usual semantics (``OR``: any alternative, ``AND``: every operand, ``WITH``: an allowed
exception). A dependency outside the allow-list fails the check unless a waiver in
``tools/license-policy.json`` names its ecosystem, name and exact licence.

Run it with ``uv run python -m railspot_tools.licenses`` (``pnpm licenses:check``). The policy is
documented in ``docs/research/LICENSING.md``.
"""

import argparse
import importlib.metadata
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal
lazy from collections.abc import Iterable, Mapping, Sequence

type Ecosystem = Literal["npm", "pypi"]

CLASSIFIER_PREFIX = "License :: OSI Approved :: "
# Licence names found in package metadata instead of SPDX identifiers. "BSD License" does not say
# which variant it is; both are allowed, so mapping it to BSD-3-Clause cannot change a decision.
ALIASES = {
    "apache 2.0": "Apache-2.0",
    "apache license 2.0": "Apache-2.0",
    "apache software license": "Apache-2.0",
    "bsd": "BSD-3-Clause",
    "bsd 2-clause license": "BSD-2-Clause",
    "bsd 3-clause license": "BSD-3-Clause",
    "bsd license": "BSD-3-Clause",
    "isc license": "ISC",
    "isc license (iscl)": "ISC",
    "mit license": "MIT",
    "mozilla public license 2.0 (mpl 2.0)": "MPL-2.0",
    "python software foundation license": "PSF-2.0",
    "the unlicense (unlicense)": "Unlicense",
}
# A longer ``License`` field is usually the full licence text rather than its name.
MAX_LICENCE_NAME_LENGTH = 80
# Workspace packages are RailSpot's own code, licensed by the repository.
WORKSPACE_PREFIX = "railspot-"
_TOKEN = re.compile(r"\s*(\(|\)|[^\s()]+)")


@dataclass(frozen=True)
class Dependency:
    """A third-party package and the licence its metadata declares."""

    ecosystem: Ecosystem
    name: str
    version: str
    licence: str | None


@dataclass(frozen=True)
class Waiver:
    """A reviewed exception for one package with one exact licence."""

    ecosystem: Ecosystem
    name: str
    licence: str
    reason: str


@dataclass(frozen=True)
class Policy:
    """Allowed SPDX licences and exceptions, and the reviewed waivers."""

    allowed: frozenset[str]
    allowed_exceptions: frozenset[str]
    waivers: tuple[Waiver, ...]

    def waiver_for(self, dependency: Dependency) -> Waiver | None:
        """Return the waiver covering this dependency, if any."""
        return next(
            (
                waiver
                for waiver in self.waivers
                if (waiver.ecosystem, waiver.name, waiver.licence)
                == (dependency.ecosystem, dependency.name, dependency.licence)
            ),
            None,
        )


class MalformedExpressionError(ValueError):
    """Raised when a licence expression does not follow the SPDX grammar."""


class _Parser:
    """Recursive-descent evaluator for SPDX licence expressions."""

    def __init__(self, expression: str, policy: Policy) -> None:
        self._tokens = _TOKEN.findall(expression)
        self._position = 0
        self._policy = policy

    def evaluate(self) -> bool:
        allowed = self._disjunction()
        if self._position != len(self._tokens):
            raise MalformedExpressionError
        return allowed

    def _peek(self) -> str | None:
        return self._tokens[self._position] if self._position < len(self._tokens) else None

    def _take(self) -> str:
        lexeme = self._peek()
        if lexeme is None:
            raise MalformedExpressionError
        self._position += 1
        return lexeme

    def _disjunction(self) -> bool:
        allowed = self._conjunction()
        while (self._peek() or "").upper() == "OR":
            self._take()
            allowed = self._conjunction() or allowed
        return allowed

    def _conjunction(self) -> bool:
        allowed = self._operand()
        while (self._peek() or "").upper() == "AND":
            self._take()
            allowed = self._operand() and allowed
        return allowed

    def _operand(self) -> bool:
        lexeme = self._take()
        if lexeme == "(":
            allowed = self._disjunction()
            if self._take() != ")":
                raise MalformedExpressionError
            return allowed
        if lexeme == ")" or lexeme.upper() in {"OR", "AND", "WITH"}:
            raise MalformedExpressionError
        allowed = normalise(lexeme) in self._policy.allowed
        if (self._peek() or "").upper() == "WITH":
            self._take()
            allowed = allowed and self._take() in self._policy.allowed_exceptions
        return allowed


def normalise(licence: str) -> str:
    """Map a licence name found in metadata to its SPDX identifier when it is a known alias."""
    return ALIASES.get(licence.strip().lower(), licence.strip())


def is_allowed(expression: str, policy: Policy) -> bool:
    """Evaluate an SPDX expression (or a known licence name) against the policy.

    Malformed or empty expressions are never allowed.
    """
    if normalise(expression) in policy.allowed:
        return True
    try:
        return _Parser(expression, policy).evaluate()
    except MalformedExpressionError:
        return False


def python_licence(
    expression: str | None, licence: str | None, classifiers: Sequence[str]
) -> str | None:
    """Pick the most reliable licence declaration from Python package metadata."""
    if expression:
        return expression
    if licence and "\n" not in licence and len(licence) <= MAX_LICENCE_NAME_LENGTH:
        return licence
    names = [
        classifier.removeprefix(CLASSIFIER_PREFIX)
        for classifier in classifiers
        if classifier.startswith(CLASSIFIER_PREFIX)
    ]
    return " OR ".join(names) or None


def python_dependencies() -> list[Dependency]:
    """List the third-party distributions installed in the current Python environment."""
    dependencies = []
    for distribution in importlib.metadata.distributions():
        metadata = distribution.metadata
        name = metadata["Name"].lower()
        if name.startswith(WORKSPACE_PREFIX):
            continue
        licence = python_licence(
            metadata.get("License-Expression"),
            metadata.get("License"),
            metadata.get_all("Classifier") or [],
        )
        dependencies.append(Dependency("pypi", name, distribution.version, licence))
    return sorted(dependencies, key=lambda dependency: (dependency.name, dependency.version))


def javascript_dependencies(report: Mapping[str, Iterable[Mapping[str, Any]]]) -> list[Dependency]:
    """Turn the output of ``pnpm licenses list --json`` into dependencies."""
    dependencies = [
        Dependency("npm", package["name"], version, licence)
        for licence, packages in report.items()
        for package in packages
        for version in package["versions"]
    ]
    return sorted(dependencies, key=lambda dependency: (dependency.name, dependency.version))


def run_pnpm_licenses(root: Path) -> dict[str, list[dict[str, Any]]]:
    """Run ``pnpm licenses list --json --recursive`` in the repository root.

    ``--recursive`` reaches the dependencies of every workspace package: without it pnpm lists the
    root's only, and the web application's would go unchecked.
    """
    executable = shutil.which("pnpm")
    if executable is None:
        message = "pnpm is not on PATH; install it or pass --pnpm-json"
        raise RuntimeError(message)
    # Fixed arguments and an executable found by shutil.which: no untrusted input reaches it.
    completed = subprocess.run(  # noqa: S603
        [executable, "licenses", "list", "--json", "--recursive"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    report: dict[str, list[dict[str, Any]]] = json.loads(completed.stdout)
    return report


def load_policy(path: Path) -> Policy:
    """Read the licence policy file."""
    document = json.loads(path.read_text(encoding="utf-8"))
    return Policy(
        allowed=frozenset(document["allowed"]),
        allowed_exceptions=frozenset(document["allowed_exceptions"]),
        waivers=tuple(
            Waiver(waiver["ecosystem"], waiver["name"], waiver["licence"], waiver["reason"])
            for waiver in document["waivers"]
        ),
    )


@dataclass(frozen=True)
class Result:
    """Outcome of checking a set of dependencies against the policy."""

    checked: tuple[Dependency, ...]
    waived: tuple[tuple[Dependency, Waiver], ...]
    violations: tuple[Dependency, ...]


def check(dependencies: Iterable[Dependency], policy: Policy) -> Result:
    """Classify every dependency as allowed, waived or violating the policy."""
    checked = tuple(dependencies)
    waived: list[tuple[Dependency, Waiver]] = []
    violations: list[Dependency] = []
    for dependency in checked:
        if dependency.licence is not None and is_allowed(dependency.licence, policy):
            continue
        waiver = policy.waiver_for(dependency)
        if waiver is None:
            violations.append(dependency)
        else:
            waived.append((dependency, waiver))
    return Result(checked, tuple(waived), tuple(violations))


def _label(dependency: Dependency) -> str:
    return f"{dependency.ecosystem} {dependency.name}@{dependency.version}"


def render(result: Result) -> str:
    """Render a plain-text report of the check."""
    ecosystems = Counter(dependency.ecosystem for dependency in result.checked)
    licences = Counter(dependency.licence or "unknown" for dependency in result.checked)
    summary = (
        f"Licence policy: {len(result.checked)} third-party packages checked "
        f"(npm {ecosystems['npm']}, pypi {ecosystems['pypi']})"
    )
    lines = [
        summary,
        *(f"  {licence}: {count}" for licence, count in sorted(licences.items())),
        f"Waived ({len(result.waived)}):",
        *(f"  {_label(item)}: {item.licence} — {waiver.reason}" for item, waiver in result.waived),
        f"Violations ({len(result.violations)}):",
        *(
            f"  {_label(item)}: {item.licence or 'no licence declared'}"
            for item in result.violations
        ),
    ]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    """Check every dependency licence and print the report.

    Args:
        argv: Command line arguments; defaults to ``sys.argv[1:]``.

    Returns:
        ``0`` when every dependency is allowed or waived, ``1`` otherwise.
    """
    parser = argparse.ArgumentParser(
        description="Check third-party licences against the RailSpot policy."
    )
    parser.add_argument("--root", type=Path, default=Path(), help="repository root")
    parser.add_argument(
        "--policy", type=Path, default=Path("tools/license-policy.json"), help="policy file"
    )
    parser.add_argument(
        "--pnpm-json", type=Path, help="pre-generated `pnpm licenses list --json` output"
    )
    arguments = parser.parse_args(argv)
    root: Path = arguments.root
    pnpm_json: Path | None = arguments.pnpm_json
    report = (
        json.loads(pnpm_json.read_text(encoding="utf-8"))
        if pnpm_json is not None
        else run_pnpm_licenses(root)
    )
    result = check(
        [*javascript_dependencies(report), *python_dependencies()], load_policy(arguments.policy)
    )
    sys.stdout.write(render(result))
    return 1 if result.violations else 0


if __name__ == "__main__":
    raise SystemExit(main())

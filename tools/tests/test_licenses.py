import json
import shutil
import subprocess
from pathlib import Path

import pytest

from railspot_tools import licenses
from railspot_tools.licenses import (
    Dependency,
    Policy,
    Waiver,
    check,
    is_allowed,
    javascript_dependencies,
    load_policy,
    main,
    python_licence,
    render,
)

POLICY_FILE = Path(__file__).resolve().parents[1] / "license-policy.json"
POLICY = Policy(
    allowed=frozenset({"MIT", "Apache-2.0", "BSD-2-Clause"}),
    allowed_exceptions=frozenset({"LLVM-exception"}),
    waivers=(Waiver("npm", "special", "Artistic-2.0", "Reviewed."),),
)


@pytest.mark.parametrize(
    ("expression", "allowed"),
    [
        ("MIT", True),
        ("MIT License", True),
        ("(MIT OR GPL-3.0-only)", True),
        ("GPL-3.0-only or MIT", True),
        ("MIT AND GPL-3.0-only", False),
        ("MIT AND (Apache-2.0 OR GPL-3.0-only)", True),
        ("Apache-2.0 WITH LLVM-exception", True),
        ("Apache-2.0 WITH Classpath-exception-2.0", False),
        ("((BSD-2-Clause))", True),
        ("BSD 2-Clause License", True),
        ("BSD 3-Clause License", False),
        ("GPL-2.0-or-later", False),
        ("LicenseRef-Proprietary", False),
        ("", False),
        ("MIT OR", False),
        ("(MIT", False),
        ("(MIT Apache-2.0)", False),
        ("MIT)", False),
        ("OR MIT", False),
    ],
)
def test_spdx_expressions_are_evaluated_against_the_policy(expression: str, allowed: bool) -> None:  # noqa: FBT001 # pytest parameters.
    assert is_allowed(expression, POLICY) is allowed


def test_python_licence_prefers_the_spdx_expression() -> None:
    classifiers = ["License :: OSI Approved :: MIT License"]

    assert python_licence("Apache-2.0", "MIT", classifiers) == "Apache-2.0"
    assert python_licence(None, "BSD-3-Clause", classifiers) == "BSD-3-Clause"
    assert (
        python_licence(None, "Long licence text\nwith several lines", classifiers) == "MIT License"
    )
    assert python_licence(None, None, [*classifiers, "Topic :: Utilities"]) == "MIT License"
    assert python_licence(None, None, []) is None


def test_javascript_report_is_flattened_per_version() -> None:
    report = {"MIT": [{"name": "type-fest", "versions": ["1.4.0", "4.41.0"]}]}

    assert javascript_dependencies(report) == [
        Dependency("npm", "type-fest", "1.4.0", "MIT"),
        Dependency("npm", "type-fest", "4.41.0", "MIT"),
    ]


def test_check_separates_allowed_waived_and_violating_dependencies() -> None:
    allowed = Dependency("npm", "vue", "3.5.46", "MIT")
    waived = Dependency("npm", "special", "1.0.0", "Artistic-2.0")
    changed = Dependency("npm", "special", "2.0.0", "GPL-3.0-only")
    undeclared = Dependency("pypi", "mystery", "0.1", None)

    result = check([allowed, waived, changed, undeclared], POLICY)

    assert result.waived == ((waived, POLICY.waivers[0]),)
    assert result.violations == (changed, undeclared)
    report = render(result)
    assert "4 third-party packages checked (npm 3, pypi 1)" in report
    assert "npm special@2.0.0: GPL-3.0-only" in report
    assert "pypi mystery@0.1: no licence declared" in report


def test_the_repository_policy_file_is_well_formed() -> None:
    policy = load_policy(POLICY_FILE)

    assert "MIT" in policy.allowed
    assert all(waiver.reason for waiver in policy.waivers)


def test_installed_python_dependencies_comply_with_the_policy() -> None:
    result = check(licenses.python_dependencies(), load_policy(POLICY_FILE))

    assert result.violations == ()
    assert all(not dependency.name.startswith("railspot-") for dependency in result.checked)


def test_cli_exit_status_reflects_violations(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    report = tmp_path / "pnpm.json"
    report.write_text(
        json.dumps({"MIT": [{"name": "vue", "versions": ["3.5.46"]}]}), encoding="utf-8"
    )

    assert main(["--pnpm-json", str(report), "--policy", str(POLICY_FILE)]) == 0
    assert "Violations (0):" in capsys.readouterr().out

    report.write_text(
        json.dumps({"AGPL-3.0-only": [{"name": "copyleft", "versions": ["1.0.0"]}]}),
        encoding="utf-8",
    )

    assert main(["--pnpm-json", str(report), "--policy", str(POLICY_FILE)]) == 1
    assert "npm copyleft@1.0.0: AGPL-3.0-only" in capsys.readouterr().out


def test_pnpm_report_is_read_from_the_pnpm_cli(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls: list[list[str]] = []

    def fake_run(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout='{"MIT": []}', stderr="")

    monkeypatch.setattr(shutil, "which", lambda _: "/usr/bin/pnpm")
    monkeypatch.setattr(subprocess, "run", fake_run)

    assert licenses.run_pnpm_licenses(tmp_path) == {"MIT": []}
    assert calls == [["/usr/bin/pnpm", "licenses", "list", "--json", "--recursive"]]


def test_missing_pnpm_is_reported(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(shutil, "which", lambda _: None)

    with pytest.raises(RuntimeError, match="pnpm is not on PATH"):
        licenses.run_pnpm_licenses(tmp_path)

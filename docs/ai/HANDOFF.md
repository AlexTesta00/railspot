# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 0 — engineering foundation (2026-11-28)

| Field         | Value                                                                                                                                                                                                                                                                                               |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | Bootstrap of RailSpot from the Project Owner's master development brief. No earlier code, repository or prototype existed.                                                                                                                                                                          |
| Objective     | A clean, reproducible, documented, buildable and tested foundation, released as `0.0.1`. No railway feature is in scope.                                                                                                                                                                            |
| Branch        | `main`. Bootstrap commits were pushed directly; from `0.0.1` onwards every change goes through a pull request.                                                                                                                                                                                      |
| Commit SHA    | Code baseline `abc76d561b280f97cfb86eee019b8b55a70107f7`, validated by [CI](https://github.com/AlexTesta00/railspot/actions/runs/46191012961) and [Security](https://github.com/AlexTesta00/railspot/actions/runs/46191012947). This handoff is committed on top of it and carries the tag `0.0.1`. |
| Repository    | <https://github.com/AlexTesta00/railspot>, public since 2026-11-28 ([ADR-0008](../architecture/adr/0008-public-repository-visibility.md))                                                                                                                                                           |
| Files changed | Initial import of 116 files; layout in [`AGENTS.md`](../../AGENTS.md) §2, tasks and commits in [`SPRINT_00.md`](../product/sprints/SPRINT_00.md).                                                                                                                                                   |
| Decisions     | ADR-0001 to ADR-0008 and decision-log entries D-0001 to D-0018 ([`DECISIONS.md`](DECISIONS.md)).                                                                                                                                                                                                    |

### Tests executed

| Gate                                   | Local run (macOS arm64)                                     | GitHub Actions on `abc76d5`              |
| -------------------------------------- | ----------------------------------------------------------- | ---------------------------------------- |
| Format check (Prettier, Ruff)          | PASS                                                        | PASS                                     |
| Lint (ESLint, Ruff)                    | PASS                                                        | PASS on Linux, macOS 15 and Windows 2025 |
| Type-check (vue-tsc, tsc, mypy strict) | PASS                                                        | PASS on Linux, macOS 15 and Windows 2025 |
| Unit and contract tests                | PASS: 25 pytest, 15 Vitest (web 14, client drift 1)         | PASS on Linux, macOS 15 and Windows 2025 |
| Coverage                               | Backend 100% (gate 80%), web 100% (gate 75%)                | PASS                                     |
| Build                                  | PASS                                                        | PASS on Linux, macOS 15 and Windows 2025 |
| End-to-end and accessibility           | PASS: 10/10, desktop and mobile Chromium, axe WCAG 2.2 A/AA | PASS                                     |
| Container images and smoke test        | PASS (production mode, non-root, headers, no access log)    | PASS                                     |
| Workflow lint (actionlint)             | PASS                                                        | PASS                                     |
| Renovate configuration (`--strict`)    | PASS                                                        | PASS                                     |
| Secret scanning (gitleaks)             | PASS, whole history                                         | PASS                                     |
| Dependency vulnerabilities (OSV)       | PASS, 2 time-boxed exceptions                               | PASS                                     |
| Commit messages (commitlint)           | PASS for every commit                                       | Runs on pull requests only               |
| Reproducibility from a fresh clone     | PASS (frozen lockfiles, `pnpm check`, end-to-end)           | —                                        |
| Integration tests with a database      | NOT RUN: no persistence layer before Sprint 2               | NOT RUN                                  |

### Open problems

1. **Renovate is not active yet**: the Project Owner must install the Renovate GitHub App on the
   repository (<https://github.com/apps/renovate>); the configuration alone does nothing.
2. ~~Branch and tag rulesets~~ — **done after tagging**: ruleset `main` (no deletion or force push,
   linear history, pull requests with rebase merge only, resolved conversations, seven required
   checks) and ruleset `release tags` (no deletion or update) are active.
3. ~~Release pipeline~~ — **verified after tagging**: the manual
   [Release run](https://github.com/AlexTesta00/railspot/actions/runs/46191519627) passed every
   quality gate on Linux, macOS and Windows; semantic-release found tag `0.0.1`, zero commits since
   it, and published nothing.
4. Human review is not enforced by rules (required approvals: 0) while the Project Owner is the
   only maintainer; reviews follow [`REVIEW_PROTOCOL.md`](REVIEW_PROTOCOL.md).
5. Decisions awaiting the Project Owner: D-0003 (documentation language), D-0010 (vulnerability
   exceptions until 2027-01-31), D-0015 (licence and legal owner), D-0016 (storing the master brief).
6. Public repository: source, business hypotheses and commit author e-mail addresses are visible;
   public source is not an open-source licence.
7. Technical debt, scheduled: import-contract check for module boundaries (Sprint 2), PostgreSQL /
   PostGIS integration tests (Sprint 2), dependency and dataset licence register (Sprint 1),
   OpenAPI breaking-change detection (first `/api/v1` resource), container image scanning and
   deployment workflows (hosting ADR), OpenTelemetry (first real request paths).
8. Changes on the Project Owner's machine: Node.js 26.13.1 through nvm (default unchanged), pnpm
   12.23.0 for it, uv 0.13.10 through Homebrew, Playwright Chromium headless shell, Docker Desktop
   started for verification, SSH key loaded into the agent for this session.

### Review requested

- **Claude** — independent review of the whole initial import (`git diff 4b825dc642cb6eb9a060e54bf8d69288fbee4904 0.0.1`,
  the empty tree to the tag) following the review protocol, with priority on: CI/CD permissions,
  pinning and release job; supply-chain settings (pnpm, uv, Renovate, OSV exceptions); the logging
  privacy fix; the application factory and the contract tests; the vue-i18n flag handling; container
  hardening; documentation that does not match the code.
- **ChatGPT** — architectural supervision of the module boundaries in
  [`OVERVIEW.md`](../architecture/OVERVIEW.md), of the Sprint 1 data-feasibility plan in
  [`SPRINT_00.md`](../product/sprints/SPRINT_00.md), and of the modelling approach for prediction
  levels 1–4 before Sprints 3 and 4.
- **Project Owner** — approve Sprint 0 and the Sprint 1 plan, install Renovate, and decide the
  open items above.

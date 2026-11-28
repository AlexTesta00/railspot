# ADR-0006: Continuous integration and quality gates

- Status: Accepted. The cross-platform cadence below (run before releases and on demand) is
  superseded by [ADR-0008](0008-public-repository-visibility.md): portability checks now run on
  every pull request and push
- Date: 2026-11-28

## Context

GitHub Actions is mandatory. The repository is private: on hosted runners, macOS minutes are billed
at ten times and Windows minutes at twice the Linux rate against the plan's included minutes. The
brief requires cross-platform compatibility checks, pipeline security and no artificially green
pipelines.

## Decision

`ci.yml` runs on every pull request and every push to main, and is reusable by `release.yml`:

| Job              | Runner                 | Gates                                                                                                                                                                                                                                                    |
| ---------------- | ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Quality gates    | ubuntu-24.04           | actionlint, commitlint (pull request range), Renovate and Compose validation, Prettier and Ruff format check, ESLint and Ruff lint, vue-tsc/tsc and mypy, Vitest and pytest (unit and contract) with coverage, build; uploads coverage and the web build |
| End-to-end tests | ubuntu-24.04           | Playwright (desktop and mobile Chromium) against the real API and the production build, axe-core accessibility checks                                                                                                                                    |
| Container images | ubuntu-24.04           | Builds both images with layer cache, starts the stack in production mode, smoke-tests health, headers, disabled docs and non-root users                                                                                                                  |
| Portability      | macos-15, windows-2025 | Lint, type-check, tests and build; runs **before every release and on demand**                                                                                                                                                                           |

`security.yml` adds gitleaks and OSV-Scanner ([ADR-0007](0007-dependency-and-supply-chain-policy.md)).

Coverage gates: backend 80% (branch coverage), frontend 75%; 90% for the domain and prediction
engine once they exist. Thresholds are never lowered to pass a build.

Pipeline hardening: actions pinned to full commit SHAs and images to digests (Renovate updates
both), top-level `contents: read`, write permissions only in the release job, `persist-credentials:
false`, no `pull_request_target`, no secrets in pull request jobs, explicit timeouts, cancellation of
superseded pull request runs, caches keyed by lockfiles, explicitly versioned runner labels.

`pnpm check` runs the same checks as the quality-gates job locally.

## Consequences

- A change that breaks only macOS or Windows is caught at the latest by the weekly release run,
  which then blocks the release until fixed. Maintainers can run the portability job on any branch
  through `workflow_dispatch`.
- Integration tests against PostgreSQL/PostGIS join the pipeline in Sprint 2, with the database.
  Until then the "integration" level is covered by in-process HTTP tests and the end-to-end suite.
- Required status checks are configured in the branch ruleset when the plan allows it.

## Alternatives considered

- Running macOS and Windows on every push: about 38 billed minutes per run for the portability job
  alone, which would exhaust the free monthly allowance with ordinary activity.
- One workflow per tool: more jobs, more billed minutes (each job is rounded up to a whole minute)
  and more required checks to maintain.

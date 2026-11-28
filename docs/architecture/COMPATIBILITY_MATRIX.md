# Compatibility matrix

Versions adopted in Sprint 0, verified on **2026-11-28** against the official sources listed below.
Rule: newest stable release that is at least 3 days old and compatible with the rest of the stack
([ADR-0003](adr/0003-runtime-and-toolchain-baseline.md),
[ADR-0007](adr/0007-dependency-and-supply-chain-policy.md)). Renovate keeps the table's subject
matter current; update this document when a runtime or a major version changes.

## Runtimes and package managers

| Component | Version                 | Released   | Rationale                                                                                  |
| --------- | ----------------------- | ---------- | ------------------------------------------------------------------------------------------ |
| Node.js   | 26.13.1 (LTS "Lithium") | 2026-11-10 | Active LTS since 2026-10-28, end of life 2029-04-30; semantic-release 26 requires ≥ 26.13  |
| pnpm      | 12.23.0                 | 2026-11-22 | Settings in `pnpm-workspace.yaml`, minimum release age, trust policy                       |
| Python    | 3.15.2                  | 2026-10-25 | Newest stable line (bugfix until 2031-10); future scientific dependencies ship 3.15 wheels |
| uv        | 0.13.10                 | 2026-11-24 | Workspace, single lockfile, relative `exclude-newer`                                       |

Node.js 24 ("Krypton") moved to maintenance on 2026-10-20 and Node.js 27 is a pre-release, so
neither was chosen. Node.js 26 no longer bundles Corepack: pnpm is installed explicitly in
containers and by `pnpm/action-setup` in CI, both from the `packageManager` field.

Python 3.14 was the conservative alternative. 3.15 was chosen because every dependency planned on
the roadmap publishes CPython 3.15 wheels for macOS, Linux and Windows: NumPy 2.5.5, SciPy 1.18.1,
Shapely 2.2.0, pyproj 3.8.0, NetworkX 3.7 (pure), SQLAlchemy 2.1.9, Alembic 1.20.1, psycopg 3.3.9
(and `psycopg-binary`), asyncpg 0.32.0. The persistence packages are installed from Sprint 2 (see
below); psycopg is not, because of its licence.

## Frontend and JavaScript tooling

| Package                                           | Version          | Notes                                                                                                              |
| ------------------------------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------ |
| vue                                               | 3.5.46           | 3.6 is still alpha                                                                                                 |
| vue-router                                        | 5.5.1            | Classic `createRouter` API; optional peers not installed                                                           |
| vue-i18n                                          | 11.4.23          | `legacy` option deprecated; mode set by compile-time flag                                                          |
| vite / @vitejs/plugin-vue                         | 8.3.8 / 6.0.11   | Vite 8.4.0 was younger than 3 days                                                                                 |
| typescript                                        | 6.0.3            | **Not 7.0**: TypeScript 7 ships no JavaScript API; typescript-eslint supports `<6.1.0` and vue-tsc needs the API   |
| vue-tsc / @vue/tsconfig                           | 3.3.14 / 0.9.1   |                                                                                                                    |
| @tsconfig/node26 / @types/node                    | 26.0.2 / 26.6.10 | Follow the Node.js runtime line                                                                                    |
| vitest / @vitest/coverage-v8                      | 5.1.2            |                                                                                                                    |
| @vue/test-utils / jsdom                           | 2.6.0 / 31.0.1   |                                                                                                                    |
| eslint                                            | 10.15.0          | Flat config only                                                                                                   |
| typescript-eslint                                 | 8.74.0           | Strict and stylistic type-checked presets                                                                          |
| eslint-plugin-vue / vue-eslint-parser             | 10.12.1 / 10.4.2 |                                                                                                                    |
| @vue/eslint-config-typescript                     | 14.9.0           | `withVueTs` API                                                                                                    |
| eslint-config-prettier / eslint-plugin-playwright | 10.1.8 / 2.12.2  |                                                                                                                    |
| prettier                                          | 3.10.1           |                                                                                                                    |
| @playwright/test / @axe-core/playwright           | 1.65.1 / 4.14.1  | Chromium headless shell 159                                                                                        |
| @hey-api/openapi-ts                               | 0.99.0           | Supports TypeScript 6; `openapi-typescript` 7.13 declares TypeScript `^5.x` and has open TypeScript 6 issues       |
| semantic-release                                  | 26.0.1           | Plugins: commit-analyzer 13.0.1, release-notes-generator 14.1.1, github 12.0.11, preset conventionalcommits 10.4.1 |
| @commitlint/cli / config-conventional             | 21.2.4           | 21.3.0 was younger than 3 days                                                                                     |
| lefthook                                          | 2.2.3            | `glob_matcher: doublestar`                                                                                         |

## Backend and Python tooling

| Package                        | Version                | Notes                                                                         |
| ------------------------------ | ---------------------- | ----------------------------------------------------------------------------- |
| fastapi                        | 0.165.0                | Included routers are no longer flattened into `app.routes`                    |
| starlette (transitive)         | 1.10.0                 | Its `TestClient` deprecates `httpx` in favour of `httpx2`                     |
| pydantic / pydantic-settings   | 2.14.4 / 2.16.3        |                                                                               |
| uvicorn                        | 0.54.0                 | 0.55.0 was released the day of verification                                   |
| httpx2                         | 2.16.2                 | Test client transport (maintained by Pydantic)                                |
| ruff                           | 0.17.6                 | Target `py315`; recommends PEP 810 `lazy` imports for annotation-only imports |
| mypy                           | 2.4.1                  | `strict` plus extra error codes, Pydantic plugin                              |
| pytest / pytest-cov / coverage | 9.2.0 / 7.1.0 / 7.17.5 | Native `[tool.pytest]` table, `strict = true`                                 |

`actionlint-py` was rejected: it ships only a source distribution that downloads the actionlint
binary at build time. actionlint runs from its official container image instead.

## Persistence (Sprint 2)

Verified on **2026-11-29** ([ADR-0011](adr/0011-persistence-stack.md)).

| Component                      | Version                           | Released   | Notes                                                                      |
| ------------------------------ | --------------------------------- | ---------- | -------------------------------------------------------------------------- |
| PostgreSQL                     | 18.7                              | 2026-11    | Current minor of the 18 line; 19.0 (2026-11-19) waits for its first minors |
| PostGIS                        | 3.7.0                             | 2026-10-30 | Supports PostgreSQL 14 to 19                                               |
| `postgis/postgis` image        | 18-3.7 (PostgreSQL 18.7-1.pgdg13) | 2026-11-24 | Digest pinned; published for `amd64` only                                  |
| sqlalchemy (asyncio extension) | 2.1.9                             | 2026-11-16 | Core API only                                                              |
| asyncpg                        | 0.32.0                            | 2026-10-06 | Apache-2.0; CPython 3.15 wheels for macOS, Linux and Windows               |
| greenlet (transitive)          | 3.5.6                             | 2026-09-14 | Required by the SQLAlchemy asyncio extension                               |
| alembic                        | 1.20.1                            | 2026-10-22 | Hand-written migrations                                                    |
| hypothesis                     | 6.170.17                          | 2026-11-20 | Releases of 2026-11-27 and later were younger than 3 days                  |
| tzdata                         | 2026.6                            | 2026-10-28 | Time zone data for zoneinfo where the system has none (Windows)            |
| import-linter / grimp          | 2.17 / 3.20                       | 2026-11-18 | Module-boundary contracts                                                  |

psycopg 3.3.9 is licensed LGPL-3.0-only, which the dependency licence policy rejects; asyncpg was
chosen instead.

## Containers and CI tools

| Image or tool                 | Version                          | Pinning                                 |
| ----------------------------- | -------------------------------- | --------------------------------------- |
| `python`                      | 3.15.2-slim-trixie               | Digest in `infra/docker/api.Dockerfile` |
| `ghcr.io/astral-sh/uv`        | 0.13.10                          | Digest                                  |
| `node`                        | 26.13.1-trixie-slim              | Digest in `infra/docker/web.Dockerfile` |
| `nginxinc/nginx-unprivileged` | 1.30.6-alpine-slim (stable line) | Digest                                  |
| `rhysd/actionlint`            | 1.7.12                           | Digest in `ci.yml`                      |
| `ghcr.io/gitleaks/gitleaks`   | 8.30.1                           | Digest in `security.yml`                |
| `google/osv-scanner-action`   | 2.7.1                            | Commit SHA                              |
| Renovate config validator     | 44.263.5                         | `RENOVATE_VERSION` in `ci.yml`          |

| GitHub Action              | Version |
| -------------------------- | ------- |
| actions/checkout           | 7.0.1   |
| actions/setup-node         | 7.1.0   |
| actions/cache              | 6.1.0   |
| actions/upload-artifact    | 7.0.2   |
| pnpm/action-setup          | 6.1.1   |
| astral-sh/setup-uv         | 10.4.0  |
| docker/setup-buildx-action | 4.4.1   |
| docker/build-push-action   | 7.4.0   |

Runners: `ubuntu-24.04` (all jobs), `macos-15` and `windows-2025` (portability job).

## Sources

- Node.js: `github.com/nodejs/Release` (`schedule.json`) and `nodejs.org/dist/index.json`.
- Python: `peps.python.org/api/release-cycle.json` and the python.org downloads API.
- Packages: the npm registry and the PyPI JSON API (versions, publication dates, engines, peer
  dependencies, wheel tags).
- Images: Docker Hub and GHCR registry APIs (tags and manifest-list digests).
- Actions and tools: GitHub releases of each project; action inputs read from `action.yml` at the
  pinned commit.
- Platform behaviour: GitHub Docs (runner labels, timezone-aware schedules, `GITHUB_TOKEN`
  triggering rules, secret-scanning availability).

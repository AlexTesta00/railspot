# AGENTS.md — Operating rules for every contributor (human or AI)

This file is the **primary source of operating rules** for the RailSpot repository. Tool-specific
files (for example [`CLAUDE.md`](CLAUDE.md)) only add instructions for one tool and must never
contradict it. Decisions approved by the Project Owner (PO), recorded in
[`docs/ai/DECISIONS.md`](docs/ai/DECISIONS.md), take precedence over autonomous proposals.

## 1. Project snapshot

RailSpot is a commercial platform for predictive railway navigation: where a train stops, where a
coach will be on the platform, which door to use and how to reach a connecting train. The vision,
scope and roadmap live in [`docs/product/`](docs/product/).

Current state (Sprint 14 — plausible walks): a FastAPI service with a pure railway domain model that
includes the geometry of cars, doors, units and formations, a geometric engine that places them
along a platform with interval uncertainty and alternative hypotheses, station layouts (platform
edges and walkway graphs with shortest and step-free walks, told step by step and withheld when
implausible against the distance between their platforms, with a report of the gaps of each map)
derived from OpenStreetMap in a separate layer for the eight pilot stations, and connections
between scheduled runs assessed with
walking times and margins as intervals; a live-data layer (GTFS-Realtime trip updates applied to
runs with freshness states, polled under the provider contract) validated on synthetic feeds only;
PostgreSQL/PostGIS persistence with reversible migrations, importers for the reviewed reference
data and for openly licensed GTFS timetables, and `/api/v1` resources (station search, coverage,
scheduled train runs with their live state, rolling-stock catalogue, coach positions, station
platforms and walks, connections, live feeds, an intake of anonymous passenger reports kept twelve
months), each limited per client in memory, with provenance and attributions, which withhold
values of sources not authorized for display; plus the data contracts, the source registry, the
station and rolling-stock catalogues, the coverage register, synthetic formation and placement
fixtures, the data-source, licence and hosting studies, a generated TypeScript client, design
tokens of the approved identity "Segnaletica", a Vue web application in Italian on that identity
(station search and pages, train runs with their live state, connections, reports, a privacy
page), installable and showing the last results without a network for up to a day, with the
screens to come designed and approved, with generated third-party notices, tests at every level, containers whose images are
scanned and whose logs hold no client address, CI/CD, Renovate and semantic-release. Nothing is
deployed: hosting is decided once the application is complete (D-0071).
**No live data, platform assignment, real formation or stopping
position exists yet**, so every real stop gets coach positions as explicit unknowns and every run
stays on schedule; no live feed is configured or enabled; the enabled sources are the Trenord
timetable and OpenStreetMap.

## 2. Repository map

| Path                      | Content                                                                         |
| ------------------------- | ------------------------------------------------------------------------------- |
| `apps/api/`               | FastAPI application (`railspot_api`), its tests and `openapi.json`              |
| `apps/web/`               | Vue 3 + TypeScript web application                                              |
| `packages/api-client/`    | TypeScript client generated from `apps/api/openapi.json`                        |
| `packages/design-tokens/` | Design tokens of the visual identity and their generated CSS                    |
| `tests/e2e/`              | Playwright end-to-end tests against the real API                                |
| `tools/`                  | Repository tooling (`railspot_tools`): data validation, licence check           |
| `data/`                   | JSON Schemas, reference data with provenance, simulated fixtures                |
| `infra/docker/`           | Container images and the NGINX configuration                                    |
| `.github/workflows/`      | CI (`ci.yml`), security (`security.yml`), release (`release.yml`)               |
| `docs/architecture/`      | Overview, compatibility matrix, ADRs (`adr/`)                                   |
| `docs/product/`           | Vision, roadmap, acceptance scenarios, sprint plans and reports                 |
| `docs/research/`          | Data-source feasibility study, licence register, map gaps of the pilot stations |
| `docs/business/`          | Customer-discovery plan and risk register                                       |
| `docs/ai/`                | Handoff, decision log, review protocol for multi-agent collaboration            |
| `docs/design/`            | Brief and handoff for Claude Design                                             |
| `docs/security/`          | Threat model                                                                    |

Directories are created only when they hold real content; do not add empty placeholders.

## 3. Commands (run from the repository root)

| Command                                | Purpose                                                                                                            |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `pnpm install`                         | Install JavaScript dependencies and the Git hooks                                                                  |
| `uv sync`                              | Install the Python workspace                                                                                       |
| `pnpm check`                           | Format check, lint, type-check, tests with coverage, build                                                         |
| `pnpm format`                          | Apply Prettier and Ruff formatting                                                                                 |
| `pnpm lint:fix`                        | Apply safe lint fixes (ESLint, Ruff)                                                                               |
| `pnpm test:e2e`                        | Build the web app and run Playwright against the real API                                                          |
| `pnpm api:generate`                    | Regenerate `apps/api/openapi.json` and the TypeScript client                                                       |
| `pnpm data:validate`                   | Validate `data/` against its schemas and cross-file references                                                     |
| `pnpm tokens:generate`                 | Regenerate the CSS of the design tokens after changing `tokens.json`                                               |
| `docker compose up --detach --wait db` | PostgreSQL/PostGIS for development and the database tests                                                          |
| `uv run railspot-api --help`           | Migrations, data imports and the map gaps (`migrate`, `import-reference`, `import-gtfs`, `import-osm`, `map-gaps`) |
| `pnpm licenses:check`                  | Check dependency licences against `tools/license-policy.json`                                                      |
| `pnpm dev:api`                         | API with auto-reload on <http://127.0.0.1:8000>                                                                    |
| `pnpm dev:web`                         | Web app on <http://127.0.0.1:5173> (proxies `/api` and `/health`)                                                  |
| `docker compose up --build --wait`     | Production images on <http://127.0.0.1:8080>                                                                       |

Details and troubleshooting: [`CONTRIBUTING.md`](CONTRIBUTING.md).

## 4. Engineering rules

- Source code, identifiers, technical comments, commit messages and documentation are in
  **English**. User-facing text is **Italian**, always through the i18n catalogue
  (`apps/web/src/locales/`), never hard-coded.
- Strict typing everywhere: mypy `strict`, TypeScript `strict` plus the extra checks configured in
  the tsconfig files. No `any`, no untyped public interfaces.
- Explicit error handling. No silent failures, no catch-all that hides a defect.
- **No unjustified suppression.** Every `noqa`, `type: ignore[code]`, `eslint-disable` or scanner
  exception states its reason next to it; scanner exceptions also carry an expiry date.
- No dead code, no avoidable duplication, no speculative abstractions, no patterns applied only to
  satisfy a methodology.
- No secrets, credentials or production values in the repository. Configuration comes from
  `RAILSPOT_*` environment variables documented in [`.env.example`](.env.example).
- `TODO` comments must reference an issue (`TODO(#123): ...`).
- Comments explain _why_; docstrings document public interfaces and complex algorithms.
- Mathematical models document formula, units (SI), sign conventions, assumptions, limits and
  references. The prediction engine prefers pure functions and immutable data.
- The railway domain must stay testable without a database, a frontend or network access: domain
  code never imports FastAPI, SQLAlchemy or provider clients (see
  [`docs/architecture/OVERVIEW.md`](docs/architecture/OVERVIEW.md)).
- Generated files (`apps/api/openapi.json`, `packages/api-client/src/generated/`,
  `packages/design-tokens/tokens.css`) are never edited by hand: change the source, run
  `pnpm api:generate` or `pnpm tokens:generate`, commit both.

## 5. Data integrity (non-negotiable)

- Never invent railway endpoints, datasets, platform coordinates, train compositions, test
  results, benchmarks, partnerships or market figures.
- Never present simulated, historical or stale data as live. Every railway datum must carry its
  source, acquisition time, validity and status (scheduled, observed or inferred).
- Never declare a station or operator as supported without the data needed for reliable guidance.
  Timetable coverage, formation coverage and station-navigation coverage are reported separately.
- Never display reliability percentages or prediction intervals that were not built and validated
  for that purpose.
- Never use an LLM to replace deterministic geometric or mathematical computation.
- Never bypass CAPTCHAs, authentication, rate limits or access controls of a data source, and never
  scrape without documented authorization.
- RailSpot is an information tool for passengers, never a train-control system. It never suggests
  running or unsafe routes, and never guarantees a connection.

## 6. Testing

- Tests are part of the change, normally in the same commit.
- Coverage gates: backend overall ≥ 80% (branch coverage), frontend ≥ 75%; domain and prediction
  engine ≥ 90% once they exist. Never raise coverage by excluding relevant code, never delete a
  failing test to make CI green.
- Ordinary CI never depends on live railway services: use reproducible fixtures. Live smoke tests,
  when they exist, are separate, limited and authorized.
- Property-based tests (Hypothesis, fast-check) are expected for mathematical invariants.
- Warnings are errors in pytest; fix deprecations when they appear.

## 7. Git workflow

- GitHub Flow: `main` is always releasable. Work on short-lived branches named `feat/`, `fix/`,
  `refactor/`, `docs/`, `test/`, `chore/`, `ci/` or `perf/` and merge through pull requests with
  **rebase and merge** (linear history). Only the Sprint 0 bootstrap was committed directly to main.
- [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): description`, small
  and atomic, scope mandatory and taken from the allow-list in
  [`commitlint.config.mjs`](commitlint.config.mjs). The commit-msg hook and CI enforce it.
- Before every commit: inspect the diff, check for secrets, run the relevant formatters, linters
  and tests. Hooks run automatically but never replace CI.
- Never rewrite published history, force-push, or merge a pull request with failing checks.
- Do not start incompatible changes on the same files in parallel; coordinate through the handoff.

## 8. Dependencies and supply chain

- One lockfile per ecosystem: `pnpm-lock.yaml` (pnpm) and `uv.lock` (uv). Both are committed and
  CI installs with `--frozen-lockfile` / `--locked`.
- Direct dependencies are pinned to exact versions. Versions younger than **3 days** are rejected
  (`minimumReleaseAge` in pnpm, `exclude-newer` in uv, `minimumReleaseAge` in Renovate).
- No alpha, beta, nightly or release-candidate versions without PO approval; no floating tags such
  as `latest` in reproducible environments. GitHub Actions are pinned to full commit SHAs and
  container images to digests.
- Dependency install scripts are denied unless reviewed and listed in `allowBuilds`
  (`pnpm-workspace.yaml`).
- Renovate is the only update bot (no Dependabot updates). Policy:
  [ADR-0007](docs/architecture/adr/0007-dependency-and-supply-chain-policy.md).

## 9. Security and privacy

- Security and privacy by design: validate every input, least privilege everywhere, restrictive
  CSP, no CORS unless a reviewed client needs it, no personal data in logs (the HTTP access log is
  disabled because it records client IP addresses).
- Never store payment card data; never build custom cryptography, authentication or payment
  processing when established solutions exist.
- Do not claim regulatory compliance (GDPR, accessibility, consumer law) without an adequate
  assessment. Threat model: [`docs/security/THREAT_MODEL.md`](docs/security/THREAT_MODEL.md).

## 10. Versions and releases

- Git tags are the only source of released versions: no `v` prefix, first tag `0.0.1`. Manifest
  versions (`0.0.0`, `0.0.0-development`) are placeholders and are never bumped by hand.
- semantic-release runs every Sunday at 18:17 Europe/Rome and on manual dispatch for hotfixes, only
  from main, only after all quality gates pass on the commit being released. It never publishes to
  npm or PyPI. See [ADR-0005](docs/architecture/adr/0005-versioning-and-release-process.md).
- Never create, move or delete a published tag.

## 11. Multi-agent collaboration

Agents cannot talk to each other directly: collaboration happens through files, pull requests and
handoffs carried by the PO.

| Role          | Responsibility                                                                             |
| ------------- | ------------------------------------------------------------------------------------------ |
| Project Owner | Final approvals, commercial and significant architectural decisions                        |
| ChatGPT       | Architectural supervision, mathematical models, requirements, strategy                     |
| Coding agent  | Implementation, repository, tests, pipelines, fixes, documentation                         |
| Claude        | Independent code and architecture review ([protocol](docs/ai/REVIEW_PROTOCOL.md))          |
| Claude Design | Visual identity, wireframes, design system, flows ([brief](docs/design/DESIGN_HANDOFF.md)) |

Every handoff ([`docs/ai/HANDOFF.md`](docs/ai/HANDOFF.md)) states: context, objective, branch,
commit SHA, files changed, decisions, tests executed, open problems and the review requested.
Significant decisions are recorded as ADRs in [`docs/architecture/adr/`](docs/architecture/adr/)
and summarized in the decision log.

## 12. Decisions that need PO approval

Ask before acting on anything that involves: costs or paid services, commercial terms or pricing,
data licensing, changes to repository visibility, destructive database migrations, changes to
released tags, major architectural changes (for example microservices), the visual identity, or
lowering any quality threshold. Reversible, low-risk technical choices can proceed when documented.

## 13. Definition of Done

A change is done only when it meets its acceptance criteria; compiles; passes format check, lint,
type-check and tests; keeps API contracts consistent (`pnpm api:generate` leaves no diff); is
documented; handles errors; introduces no known unmanaged vulnerability; respects privacy; presents
no simulated data as real; is recorded in conforming commits; passes CI; and is reviewable through a
pull request. Untested functionality is never declared production-ready.

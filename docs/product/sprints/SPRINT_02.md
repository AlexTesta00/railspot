# Sprint 2 — Railway domain

- Start: 2026-11-28, after the Project Owner approved Sprint 1 and its data gate.
- Goal: the railway domain model, its persistence in PostgreSQL/PostGIS, importers for the
  reviewed reference data and for openly licensed regional timetables, and the first `/api/v1`
  resources: station search, coverage and train-run lookup. Every value keeps its provenance.
- Data gate ([ADR-0010](../../architecture/adr/0010-data-source-strategy-for-the-pilot.md)):
  static data only. No real-time status, platform assignment or train formation; RINF and National
  Access Point data are not shown to users.
- Branch: `feat/s02-railway-domain`, merged into `main` through one pull request.
- Status: **in progress.**

## Rules for this sprint

- The domain stays pure Python: no FastAPI, Pydantic, SQLAlchemy, driver or network import, and
  the rule is enforced in CI.
- Only sources whose registry entry is enabled can be imported; importers read files that a person
  downloaded under the source's terms, never the network.
- Expired timetables are refused; a train run outside a timetable's validity is reported as not
  covered, never extrapolated.
- Attribution required by a source's licence travels with every API response that contains its
  data.
- Migrations are hand-written, reviewed and reversible; their downgrade is tested.

## Tasks

### S02-C01 — Close the Sprint 1 handoff

- Objective: the approval, the merge of pull request #1 and the commit references on `main`.
- Files: `docs/product/sprints/SPRINT_01.md`, `docs/ai/HANDOFF.md`, `docs/ai/DECISIONS.md`,
  ADR-0010, `docs/product/ROADMAP.md`.
- Commit: `docs(ai): record the sprint 1 approval and merge`.

### S02-C02 — Plan the sprint

- Objective: this document.
- Commit: `docs(product): plan sprint 2 railway domain`.

### S02-C03 — Persistence stack

- Objective: an ADR for PostgreSQL 18 and PostGIS 3.7, SQLAlchemy Core with the asyncpg driver,
  Alembic, and how provenance is stored; the compatibility matrix updated with verified versions.
- Acceptance: versions are stable, at least three days old and recorded with their sources; the
  driver's licence is allowed by the policy.
- Commit: `docs(architecture): choose the persistence stack`.

### S02-C04 — Domain model

- Objective: immutable value objects for provenance and sourced values, stations, data sources,
  coverage, service-day time, service calendars and train runs.
- Acceptance: invalid values are rejected at construction; GTFS time semantics follow the
  specification (time measured from noon minus 12 hours of the service day), including
  daylight-saving changes.
- Tests: unit tests; property-based tests (Hypothesis) for time arithmetic and calendars;
  coverage of the domain ≥ 90%.
- Commits: `feat(domain): add provenance and the station model`,
  `feat(domain): add service-day time, calendars and train runs`.

### S02-C05 — Database in development and CI

- Objective: a PostGIS service in Compose and in the CI quality gates, the database settings, the
  engine lifecycle and `GET /ready`.
- Acceptance: the API starts without a database and reports it as unavailable; `/ready` fails when
  the database is unreachable or not migrated; database tests run in CI and cannot be skipped there.
- Commits: `feat(api): connect to the database and report readiness`,
  `ci(github): run database tests against postgis`.

### S02-C06 — Schema and migrations

- Objective: tables for sources, stations, coverage and timetables, with constraints that mirror
  the data contracts (sourced shape, enabled sources need an authorization).
- Acceptance: upgrade and downgrade are tested against PostGIS.
- Commit: `feat(api): add the reference and timetable schema`.

### S02-C07 — Reference importer

- Objective: `railspot-api import-reference` loads the source registry, the station catalogue and
  the coverage register in one transaction.
- Acceptance: idempotent; invalid files are rejected with their location; nothing is half-imported.
- Commit: `feat(api): import the reference data`.

### S02-C08 — Regional timetable importer

- Objective: `railspot-api import-gtfs` loads a GTFS file of an enabled source, with its validity;
  the Trenord timetable is enabled in the registry with the attribution its licence requires.
- Acceptance: tested on a small synthetic feed; malformed files are rejected with file and line;
  expired feeds are refused.
- Commits: `feat(data): enable the trenord timetable and record attributions`,
  `feat(api): import regional gtfs timetables`.

### S02-C09 — First API resources

- Objective: `GET /api/v1/stations` (name and proximity search), `GET /api/v1/stations/{id}`,
  `GET /api/v1/coverage` and `GET /api/v1/train-runs`, with provenance and attribution; the OpenAPI
  contract and the TypeScript client regenerated.
- Acceptance: bounded inputs and results; structured errors; explicit unknowns; the API degrades
  with 503 when the database is unavailable.
- Commit: `feat(api): expose stations, coverage and train runs`.

### S02-C10 — Module boundaries

- Objective: an import-contract check (import-linter) for the layers and the pure domain, in
  `pnpm lint` and CI.
- Commit: `chore(api): enforce the module boundaries`.

### S02-C11 — Containers

- Objective: the API image ships the reviewed reference data and the CLI; Compose migrates and
  imports before the API starts; the CI smoke test checks readiness and a station search.
- Commit: `feat(docker): migrate and import reference data in the compose stack`.

### S02-C12 — Report and handoff

- Objective: documentation, the sprint report, the handoff and the pull request.
- Commit: `docs(ai): add the sprint 2 report and handoff`.

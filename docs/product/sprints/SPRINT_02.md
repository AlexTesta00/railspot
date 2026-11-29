# Sprint 2 — Railway domain

- Start: 2026-11-28, after the Project Owner approved Sprint 1 and its data gate.
- Goal: the railway domain model, its persistence in PostgreSQL/PostGIS, importers for the
  reviewed reference data and for openly licensed regional timetables, and the first `/api/v1`
  resources: station search, coverage and train-run lookup. Every value keeps its provenance.
- Data gate ([ADR-0010](../../architecture/adr/0010-data-source-strategy-for-the-pilot.md)):
  static data only. No real-time status, platform assignment or train formation; RINF and National
  Access Point data are not shown to users.
- Branch: `feat/s02-railway-domain`, merged into `main` through one pull request.
- Status: **completed and approved by the Project Owner on 2026-11-29**; merged into `main`
  through pull request [AlexTesta00/railspot#2](https://github.com/AlexTesta00/railspot/pull/2).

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

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                           | Outcome                                                                                                        | Commits                         |
| ------- | ------------------------------ | -------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| S02-C01 | Close the Sprint 1 handoff     | Approval, merge and commit references on `main` recorded                                                       | `6507505`                       |
| S02-C02 | Plan the sprint                | This plan                                                                                                      | `3d4ea59`                       |
| S02-C03 | Persistence stack              | ADR-0011; versions verified (PostgreSQL 18.7, PostGIS 3.7.0, SQLAlchemy 2.1.9, asyncpg 0.32.0, Alembic 1.20.1) | `cbdadba`                       |
| S02-C04 | Domain model                   | Pure domain; 95 domain tests including Hypothesis properties; 100% domain coverage                             | `8793214`, `e133d49`            |
| S02-C05 | Database in development and CI | Settings, engine, `GET /ready`, hardened PostGIS in Compose with a separate test database, PostGIS in CI       | `db87e13`, `63b84cc`            |
| S02-C06 | Schema and migrations          | Migration 0002 with sourced-shape and authorization checks; drift, downgrade and constraint tests              | `cb91cac`                       |
| S02-C07 | Reference importer             | `railspot-api migrate` and `import-reference`; problems reported with file and JSON pointer                    | `022f44d`                       |
| S02-C08 | Regional timetable importer    | Trenord enabled with attributions; `import-gtfs`; the real Trenord timetable imports completely in about 4 s   | `b387e0a`, `5fb774d`            |
| S02-C09 | First API resources            | Stations (name and proximity), station detail, coverage, train runs; problem details; contract regenerated     | `e5e5d2e`                       |
| S02-C10 | Module boundaries              | Three import-linter contracts in `pnpm lint`; they also catch lazy imports                                     | `a583c03`, `a28aa40`, `3704420` |
| S02-C11 | Containers                     | Reference data in the image, Compose migrate job, smoke test of readiness and search through NGINX             | `de4ac09`                       |
| S02-C12 | Report and handoff             | ADR-0012, guides, threat model, this report, the handoff and the pull request                                  | the closing commits             |

### Deviations from the plan

- The registry change (S02-C08, `b387e0a`) came before the reference importer (S02-C07), which
  needed the new `attribution` field.
- Migration 0002 was changed during the sprint, before reaching `main`, to add
  `timetable_trip_numbers`: real feeds showed trains with two numbers.
- Added: per-source numbering rules for the GTFS feeds, an ADR for the API conventions
  (ADR-0012), a licence-check fix for spelled-out BSD names (`a583c03`), and coverage measured by
  directory so that migrations are measured.
- The station search does not use a trigram index: seven stations do not need one.

## What the real data showed

- **Trenord** writes train numbers as `<line> - <number>`, and one number can name two runs on the
  same date (2153 on 2026-12-01: RE11 Milano Centrale → Bozzolo and R17 Milano Cadorna → Como Lago),
  hence lookups that return lists and risk R-18.
- **Tuscany** pads numbers with zeros and joins the two numbers of a train that changes number with
  `*`; 64 trips do so.
- Both full feeds pass every validation rule: 8,470 Trenord trips (90,553 stop times, 385,197
  service dates) and 1,118 Tuscany trips. The Tuscany import is refused, as intended, because the
  source is not enabled.

## Problems found and solved during the sprint

| Problem                                                                       | Resolution                                                                           |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| psycopg is LGPL-3.0-only, which the licence policy rejects                    | asyncpg (Apache-2.0) through SQLAlchemy's asyncio extension (ADR-0011)               |
| The PostGIS image reported healthy while its initialisation was still running | Health check over TCP, which the temporary initialisation server does not open       |
| Alembic runs its own event loop, which async tests cannot call                | Migrations run in a worker thread from async tests                                   |
| Coverage did not measure the migrations                                       | `source` given as directories: Alembic loads migrations under its own module names   |
| Python's aware-datetime arithmetic works on wall time                         | Noon converted to UTC before subtracting 12 hours; properties tested with Hypothesis |
| Historic zones skip or repeat noon (Samoa 2011, Alaska 1867)                  | Explicit checks, tested on those dates                                               |
| Binary `COPY` cannot encode geography values                                  | Stops inserted normally, the large tables copied                                     |
| `array_agg … WITHIN GROUP` is not valid for `array_agg`                       | `aggregate_order_by`, caught by the database tests                                   |
| Some packages declare "BSD 2-Clause License" instead of an SPDX identifier    | Mapped in the licence check, with tests                                              |
| import-linter's cache was picked up by Prettier                               | Ignored in Git                                                                       |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 3 — train digital twin (not started)

| ID      | Task                                                                                                                                                         |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| S03-C01 | Domain model of rolling stock: vehicle types, cars, lengths (m), doors with offsets and widths as sourced values, coach numbering and orientation            |
| S03-C02 | Formations as ordered units with orientation; composition rules (coupled units, reversals) as pure functions with property-based tests                       |
| S03-C03 | JSON Schema and catalogue for rolling stock, filled only from sources whose terms allow it (Wikidata, CC0) and otherwise explicit unknowns                   |
| S03-C04 | Synthetic formation fixtures for tests; no formation of a real run, which no authorized source provides                                                      |
| S03-C05 | Read-only `/api/v1/rolling-stock` resources with provenance                                                                                                  |
| S03-C06 | Follow-ups of Sprint 2: third-party notices for the web bundle, a documented refresh procedure for the regional timetables, a design-brief update (ADR-0012) |
| S03-C07 | Report and handoff                                                                                                                                           |

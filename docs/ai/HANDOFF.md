# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 1 — data feasibility (2026-11-28)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                    |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 0 and started Sprint 1 on 2026-11-28. Plan and report: [`SPRINT_01.md`](../product/sprints/SPRINT_01.md).                                                                                                                                                                                                              |
| Objective     | Establish which railway data RailSpot can lawfully obtain and lay down the data contracts, reference data and fixtures the next sprints build on. No live integration and no railway feature.                                                                                                                                                            |
| Branch        | `feat/s01-data-feasibility`, pull request [AlexTesta00/railspot#1](https://github.com/AlexTesta00/railspot/pull/1), based on `main` at `21e985e` (tag `0.0.1`).                                                                                                                                                                                          |
| Commit SHA    | Work baseline `43602ff`; this handoff and the sprint report are committed on top of it as the head of the pull request, whose checks validate the whole branch.                                                                                                                                                                                          |
| Files changed | 44 files, about 5,100 lines added: `data/` (6 schemas, source registry, station catalogue, coverage register, AS-001 fixture), `tools/` (`railspot-tools`: data validator, licence check, tests), `docs/research/` (source study, licence register), `docs/business/`, ADR-0009 and ADR-0010, the provider contract, the guides and the CI licence step. |
| Decisions     | ADR-0009 (adopted), ADR-0010 (proposed); decision-log entries D-0019 to D-0025 ([`DECISIONS.md`](DECISIONS.md)).                                                                                                                                                                                                                                         |

### Tests executed

| Gate                                   | Local run (macOS arm64, 2026-11-28)                                     | GitHub Actions                  |
| -------------------------------------- | ----------------------------------------------------------------------- | ------------------------------- |
| Format check (Prettier, Ruff)          | PASS                                                                    | Checks of the pull request head |
| Lint (ESLint, Ruff)                    | PASS                                                                    | Checks of the pull request head |
| Type-check (vue-tsc, tsc, mypy strict) | PASS (mypy: 18 files)                                                   | Checks of the pull request head |
| Dependency licences                    | PASS: 479 packages (441 npm, 38 PyPI), 2 waivers, 0 violations          | Checks of the pull request head |
| Unit and contract tests                | PASS: 73 pytest (API 25, tools 48), 15 Vitest                           | Checks of the pull request head |
| Data validation                        | PASS: 4 data files, cross-file references and document links            | Part of the pytest suite        |
| Coverage                               | Python 100% (gate 80%), web 100% (gate 75%)                             | Checks of the pull request head |
| Build                                  | PASS                                                                    | Checks of the pull request head |
| End-to-end and accessibility           | PASS: 10/10, desktop and mobile Chromium, axe WCAG 2.2 A/AA             | Checks of the pull request head |
| Container images                       | Built after the API Dockerfile change; tools not installed in the image | Checks of the pull request head |
| Integration tests with a database      | NOT RUN: no persistence layer before Sprint 2                           | NOT RUN                         |
| Live data-source tests                 | NOT RUN by design: no source is enabled                                 | NOT RUN                         |

### Open problems

1. **No lawful source for real-time status, platform assignment or train formation** (risk R-01).
   The data gate recommends static data only for Sprint 2 (ADR-0010, proposed).
2. **Licences to clarify**: the National Access Point files state none (R-14); RINF data are
   owned by RFI, which has not stated reuse terms; the Tuscany feed's CC BY version is unknown.
3. **Expiry**: the regional timetables expire on 2026-12-12 (R-15).
4. **Research disclosures** for the reviewer: pages on trenord.it, sbb.ch and opendata.swiss were
   read once in a browser after refusing automated access; two terms documents were seen only as
   search excerpts; one `HEAD` request checked the ViaggiaTreno address. Details in the
   [study](../research/DATA_SOURCES.md#method-and-limits).
5. **Not examined in depth**: ERATV, Wikidata's rolling-stock items, the Swiss formation data, the
   Italo NeTEx files station by station.
6. **Decisions awaiting the Project Owner**: D-0022 (dependency licence policy), D-0024 (data
   gate), D-0025 (data-acquisition track and legal opinion), and from Sprint 0 D-0003, D-0010,
   D-0015, D-0016.
7. **Renovate is still not active**: the Project Owner must install the Renovate GitHub App.
8. **Customer discovery** has a plan only; a privacy notice and a consent form are needed before
   the first interview.
9. Technical debt, scheduled: a third-party notices file for the web bundle before the first public
   deployment; licences of container OS packages; import-contract check, PostgreSQL / PostGIS and
   integration tests (Sprint 2); OpenAPI breaking-change detection (first `/api/v1` resource);
   image scanning and deployment workflows (hosting ADR); OpenTelemetry (first real request paths).
10. Human review is still not enforced by rules (required approvals: 0) while the Project Owner is
    the only maintainer; reviews follow [`REVIEW_PROTOCOL.md`](REVIEW_PROTOCOL.md).
11. The repository is public (ADR-0008, risk R-11 accepted): the source study, the licence analysis
    and the business documents of this sprint are public as soon as they are pushed.

### Review requested

- **Claude** — independent review of `git diff main...feat/s01-data-feasibility` following the
  review protocol, with priority on: licence and commercial-reuse conclusions against their
  evidence; anything that could present simulated, stale or unlicensed data as real; the JSON
  Schemas (sourced shape, conditional rules); the validator (cross-file checks, anchors); the
  licence checker (SPDX parsing, waivers); consistency between the study, the registry and the
  coverage register.
- **ChatGPT** — architectural supervision of the data strategy (ADR-0010), of the provenance and
  coverage model (ADR-0009) and of the proposed Sprint 2 scope.
- **Project Owner** — approve Sprint 1 and the data gate, decide the data-acquisition track and the
  legal opinion, install Renovate, and decide the open items above.

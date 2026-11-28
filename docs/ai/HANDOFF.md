# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 2 — railway domain (2026-11-29)

| Field         | Value                                                                                                                                                                                                                                                                                                                         |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 1 and its data gate on 2026-11-28; pull request #1 was merged. Plan and report: [`SPRINT_02.md`](../product/sprints/SPRINT_02.md).                                                                                                                                                          |
| Objective     | The railway domain, its persistence in PostgreSQL/PostGIS, importers for the reference data and for openly licensed regional timetables, and the first `/api/v1` resources, within the static-data limits of ADR-0010.                                                                                                        |
| Branch        | `feat/s02-railway-domain`, pull request [AlexTesta00/railspot#2](https://github.com/AlexTesta00/railspot/pull/2), based on `main` at `362f584`.                                                                                                                                                                               |
| Commit SHA    | Work baseline `7034920`; this handoff and the sprint report are committed on top of it as the head of the pull request, whose checks validate the whole branch.                                                                                                                                                               |
| Files changed | 91 files: the domain, application, HTTP and infrastructure layers of `apps/api` (with migrations, importers and the `railspot-api` CLI) and their tests, the regenerated contract and client, Compose and CI (PostGIS), the registry (attributions, Trenord enabled), ADR-0011 and ADR-0012, the guides and the threat model. |
| Decisions     | ADR-0011 and ADR-0012 (adopted); decision-log entries D-0026 to D-0032 ([`DECISIONS.md`](DECISIONS.md)).                                                                                                                                                                                                                      |

### Tests executed

| Gate                                     | Local run (macOS arm64, PostGIS under emulation, 2026-11-29)             | GitHub Actions                   |
| ---------------------------------------- | ------------------------------------------------------------------------ | -------------------------------- |
| Format check (Prettier, Ruff)            | PASS                                                                     | Checks of the pull request head  |
| Lint (ESLint, Ruff, import contracts)    | PASS: 3 contracts kept                                                   | Checks of the pull request head  |
| Type-check (vue-tsc, tsc, mypy strict)   | PASS                                                                     | Checks of the pull request head  |
| Dependency licences                      | PASS: 493 packages (441 npm, 52 PyPI), 2 waivers, 0 violations           | Checks of the pull request head  |
| Unit, property, contract, database tests | PASS: 300 pytest (API 250, tools 50), 15 Vitest                          | PostGIS service, mandatory       |
| Coverage                                 | Python 98% (gate 80%; domain 100%, gate 90%), web 100% (gate 75%)        | Checks of the pull request head  |
| Build                                    | PASS                                                                     | Checks of the pull request head  |
| End-to-end and accessibility             | PASS: 10/10, desktop and mobile Chromium, axe WCAG 2.2 A/AA              | Checks of the pull request head  |
| Container stack                          | PASS: migrate job, `/ready`, station search and train runs through NGINX | Smoke test extended              |
| Real timetables (manual, not in CI)      | Trenord imported (8,470 trips); Tuscany validated and refused (disabled) | Not run: CI uses synthetic feeds |
| Live data-source tests                   | NOT RUN by design: no live source exists                                 | NOT RUN                          |

### Open problems

1. **Data gate unchanged**: no lawful source for real-time status, platform assignment or train
   formation (R-01); the API returns platforms as explicit unknowns.
2. **One number, several runs**: a public number can name two runs on one date (R-18); the API
   returns lists, and the future interface must let passengers choose.
3. **Timetable refresh is manual**: the Trenord file covers service dates until 2026-12-12; the
   next file must be downloaded and imported by a person (R-15).
4. **Local PostGIS is emulated on Apple Silicon** (amd64-only image); hosting must offer
   PostgreSQL 18 with PostGIS 3.7 or later.
5. **Database roles**: development and CI use a single superuser; separate least-privilege roles
   for migrations and for the API come with the hosting decision.
6. **Decisions awaiting the Project Owner**: D-0022 (dependency licence policy), D-0025
   (data-acquisition track and legal opinion), and from Sprint 0 D-0003, D-0010, D-0015, D-0016.
7. **Renovate is still not active**: the Project Owner must install the Renovate GitHub App.
8. **Release**: the scheduled release of Sunday 2026-11-29 publishes the Sprint 1 work on `main`
   as 0.1.0 (its `feat` commits), as the approved release process foresees.
9. Technical debt, scheduled: third-party notices for the web bundle; licences of container OS
   packages; OpenAPI breaking-change detection; rate limiting before any public deployment; image
   scanning and deployment workflows (hosting ADR); OpenTelemetry.
10. Human review is still not enforced by rules (required approvals: 0) while the Project Owner is
    the only maintainer; the repository is public (ADR-0008).

### Review requested

- **Claude** — independent review of `git diff main...feat/s02-railway-domain` following the
  review protocol, with priority on: the GTFS time semantics and their property tests; the schema
  constraints against the data contracts; the SQL repositories (parameters, `LIKE` escaping,
  spatial queries); the importers' validation and transactionality; the API conventions of
  ADR-0012; anything that could show unlicensed, expired or invented data.
- **ChatGPT** — architectural supervision of ADR-0011 and ADR-0012, of the domain model before
  the train digital twin (Sprint 3), and of the proposed Sprint 3 scope.
- **Project Owner** — approve Sprint 2, decide the open items above, and install Renovate.

# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 4 — geometric prediction (2026-11-29)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                          |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 3 on 2026-11-29; pull request #3 was merged. Plan and report: [`SPRINT_04.md`](../product/sprints/SPRINT_04.md).                                                                                                                                                                                                             |
| Objective     | The geometric engine that places a formation along a platform with interval uncertainty and alternative hypotheses, its mathematical validation, and a coach-position resource that answers real stops with explicit unknowns while no authorized source exists.                                                                                               |
| Branch        | `feat/s04-geometric-prediction`, pull request [AlexTesta00/railspot#4](https://github.com/AlexTesta00/railspot/pull/4), based on `main` at `b68fc29`.                                                                                                                                                                                                          |
| Commit SHA    | Work baseline `10437fa`; this handoff and the sprint report are committed on top of it as the head of the pull request, whose checks validate the whole branch.                                                                                                                                                                                                |
| Files changed | 41 files: the platform axis, intervals and placement engine of the domain, the coach-position use case and resource in `apps/api` with their tests and shared helpers, the regenerated contract and client, the placement fixture and its schema, the engine's registry entry, the CI smoke test, ADR-0014, the validation note, and the guides and registers. |
| Decisions     | ADR-0014 (adopted); decision-log entries D-0038 to D-0040 ([`DECISIONS.md`](DECISIONS.md)); the validation note [`GEOMETRIC_ENGINE.md`](../architecture/GEOMETRIC_ENGINE.md).                                                                                                                                                                                  |

### Tests executed

| Gate                                     | Local run (macOS arm64, PostGIS under emulation, 2026-11-29)                                                                              | GitHub Actions                  |
| ---------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| Format check (Prettier, Ruff)            | PASS                                                                                                                                      | Checks of the pull request head |
| Lint (ESLint, Ruff, import contracts)    | PASS: 3 contracts kept                                                                                                                    | Checks of the pull request head |
| Type-check (vue-tsc, tsc, mypy strict)   | PASS                                                                                                                                      | Checks of the pull request head |
| Dependency licences                      | PASS: 493 packages (441 npm, 52 PyPI), 2 waivers, 0 violations; no new dependency                                                         | Checks of the pull request head |
| Unit, property, contract, database tests | PASS: 411 pytest (API 361, tools 50), 21 Vitest; the property tests also passed with eight further seeds                                  | PostGIS service, mandatory      |
| Coverage                                 | Python 98% (gate 80%; domain, prediction engine and use cases 100%, gate 90%), web 100% (gate 75%)                                        | Checks of the pull request head |
| Build                                    | PASS                                                                                                                                      | Checks of the pull request head |
| Data and contract                        | PASS: 7 data files valid; `pnpm api:generate` leaves no diff                                                                              | Checks of the pull request head |
| End-to-end and accessibility             | PASS: 10/10, desktop and mobile Chromium, axe WCAG 2.2 A/AA                                                                               | Checks of the pull request head |
| Container stack                          | PASS: migrate job (26 sources), `/ready`, coach positions through NGINX, rolling stock, notices; a real Trenord run answers with unknowns | Smoke test extended             |
| Mathematical validation                  | PASS: the synthetic worked example (8 cars, 12 doors, 4 coach summaries) matches the engine                                               | Checks of the pull request head |
| Live data-source tests                   | NOT RUN by design: no live source exists                                                                                                  | NOT RUN                         |

### Open problems

1. **Data gate unchanged**: no lawful source for formations, platform assignment, platform
   geometry or stopping positions (R-01, R-17, R-19), so every real stop gets coach positions as
   explicit unknowns; their accuracy against real stops cannot be measured yet.
2. **OpenStreetMap for Sprint 5**: the station digital twin needs OpenStreetMap geometry; storing a
   derived database raises ODbL's share-alike terms (R-02), a licensing decision for the Project
   Owner before Sprint 5 starts.
3. **Timetable refresh is due**: the Trenord file covers service dates until 2026-12-12. The
   procedure of [`CONTRIBUTING.md`](../../CONTRIBUTING.md) §7 must be followed from 2026-12-13
   (R-15); the download is a manual step that needs the Project Owner's go-ahead.
4. **One number, several runs** (R-18): lookups return lists; the interface must let passengers
   choose.
5. **Local environment and database roles**: PostGIS runs under emulation on Apple Silicon; one
   superuser serves development and CI until the hosting decision brings least-privilege roles.
6. **Decisions awaiting the Project Owner**: D-0025 (data-acquisition track and legal opinion, the
   gate for every input of the coach positions), D-0022 (dependency licence policy), and from
   Sprint 0 D-0003, D-0010 (exceptions expiring on 2027-01-31), D-0015, D-0016.
7. **Renovate is still not active**: the Project Owner must install the Renovate GitHub App.
8. **Release**: the scheduled release of Sunday 2026-11-29 at 18:17 publishes what `main` holds
   then, as the approved release process foresees.
9. Technical debt, scheduled: licences of container OS packages; OpenAPI breaking-change
   detection; rate limiting before any public deployment; image scanning and deployment workflows
   (hosting ADR); OpenTelemetry.
10. Human review is still not enforced by rules (required approvals: 0) while the Project Owner is
    the only maintainer; the repository is public (ADR-0008).

### Review requested

- **Claude** — independent review of `git diff main...feat/s04-geometric-prediction` following the
  review protocol, with priority on: the formulas of `domain/placement.py` against the validation
  note; the semantics of closed, degenerate and touching intervals; whether the property tests
  check the right invariants; the use case's provenance (validity of the inputs, display policy,
  attributions); the API contract (`certain: null` as an empty set, not an unknown); that no
  probability, percentage or invented tolerance appears anywhere.
- **ChatGPT** — architectural supervision of ADR-0014 (the uncertainty representation, and how
  other uncertainties such as car-length tolerances could join it) and of the proposed Sprint 5
  scope.
- **Project Owner** — approve Sprint 4; decide D-0025 and the OpenStreetMap share-alike question
  for Sprint 5; install Renovate.

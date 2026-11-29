# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 6 — transfer engine (2026-11-29)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                    |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 5 on 2026-11-29; pull request #5 was merged. Plan and report: [`SPRINT_06.md`](../product/sprints/SPRINT_06.md).                                                                                                                                                                                                       |
| Objective     | Connections at a station between scheduled runs, with walks bounded over the station's platforms, walking times and margins as intervals from documented walking speeds, states that are never guarantees, the acceptance scenario AS-001 worked through, and a connection resource.                                                                     |
| Branch        | `feat/s06-transfer-engine`, pull request [AlexTesta00/railspot#6](https://github.com/AlexTesta00/railspot/pull/6), based on `main` at `f048686`.                                                                                                                                                                                                         |
| Commit SHA    | Work baseline `8a71cda`; the closing commits follow it as the head of the pull request, whose checks validate the whole branch.                                                                                                                                                                                                                          |
| Files changed | 40 files: the transfer model and track walks of the domain, the walking-speed assumption, the departures query and the connection use case and resource in `apps/api` with their tests, the regenerated contract and client, the MUTCD registry entry, the AS-001 fixture and worked example, the CI smoke test, ADR-0016, and the guides and registers. |
| Decisions     | ADR-0016 (accepted); decision-log entries D-0046 to D-0048 ([`DECISIONS.md`](DECISIONS.md)); risk R-21.                                                                                                                                                                                                                                                  |

### Tests executed

| Gate                                               | Local run (macOS arm64, PostGIS under emulation, 2026-11-29)                                                     | GitHub Actions                  |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| Format, lint (3 import contracts kept), type-check | PASS                                                                                                             | Checks of the pull request head |
| Dependency licences                                | PASS; no new dependency                                                                                          | Checks of the pull request head |
| Unit, property, contract, database tests           | PASS: 485 pytest with the database (coverage 97.9%), 21 Vitest                                                   | PostGIS service, mandatory      |
| Real data (manual, not in CI)                      | Connections of Trenord 2931 at Milano Centrale through the API; AS-001 on the real layout                        | Not run                         |
| End-to-end and accessibility                       | PASS: 10/10, desktop and mobile Chromium, axe WCAG 2.2 A/AA                                                      | Checks of the pull request head |
| Container stack                                    | PASS: migrate job, the eight real connections of Trenord 2931 at Milano Centrale through NGINX with their notice | Smoke test extended             |

### Open problems

1. **Data gate unchanged** for platform assignment, formations, stopping positions and real-time
   data (R-01, R-17, R-19): connections are assessed on schedule and mostly "depend" on platforms.
2. **Walking speeds are an assumption** (R-21): U.S. design speeds, not validated in Italian
   stations; time on stairs, escalators and lifts is not included.
3. **Map quality** (R-20) and **manual data refresh** (Trenord from 2026-12-13, OpenStreetMap when
   stations change; both need the Project Owner's go-ahead to download).
4. **Sprint 7 needs a choice**: live data has no authorized source; see the proposal in the report.
5. **Decisions awaiting the Project Owner**: D-0025, D-0022, D-0003, D-0010 (exceptions expiring on
   2027-01-31), D-0015, D-0016; Renovate is still not installed.
6. Technical debt, scheduled: licences of container OS packages; OpenAPI breaking-change
   detection; rate limiting before any public deployment; image scanning and deployment workflows;
   OpenTelemetry; human review not enforced by rules.

### Review requested

- **Claude** — independent review of `git diff main...feat/s06-transfer-engine`, with priority on:
  the interval formulas and states of `domain/transfer.py`; the walk bounds; the departures query
  (service-day times, the same-date limit); the stop-to-station matching rule; that no answer can
  read as a guarantee.
- **ChatGPT** — architectural supervision of ADR-0016, in particular the walking-speed assumption
  and the treatment of vertical movement, and the choice for Sprint 7.
- **Project Owner** — approve Sprint 6 and choose the Sprint 7 option.

# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 7 — live-data foundations (2026-11-30)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                                                                    |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 6 on 2026-11-30 and chose option A, the live-data foundations on synthetic feeds (D-0049); pull request #6 was merged. Plan and report: [`SPRINT_07.md`](../product/sprints/SPRINT_07.md).                                                                                                                                                                             |
| Objective     | The layer that will carry live data once a source is authorized: live updates of runs with the GTFS-Realtime propagation rules and freshness, a GTFS-Realtime decoder, pollers under the provider contract, and train runs and connections that use fresh live data and otherwise stay on schedule, saying why.                                                                                          |
| Branch        | `feat/s07-live-data-foundations`, merged into `main` on 2026-11-30 through pull request [AlexTesta00/railspot#7](https://github.com/AlexTesta00/railspot/pull/7) (rebase and merge) after the Project Owner approved the sprint.                                                                                                                                                                         |
| Commit SHA    | Work baseline `0f40814`; this handoff and the sprint report are `2afc374`, the head of `main` after the merge. All seven pull-request checks passed on the branch head.                                                                                                                                                                                                                                  |
| Files changed | 49 files: the live-update model of the domain, the GTFS-Realtime decoder, the HTTPS fetcher and the pollers, the live state of train runs and connections and the live-feed resource in `apps/api` with their tests and synthetic feeds, the settings and `.env.example`, `httpx2` as an API dependency, the regenerated contract and client, the CI smoke test, ADR-0017, and the guides and registers. |
| Decisions     | D-0049 (approved); ADR-0017 (accepted); decision-log entries D-0050 to D-0053 ([`DECISIONS.md`](DECISIONS.md)); risk R-22.                                                                                                                                                                                                                                                                               |

### Tests executed

| Gate                                               | Local run (macOS arm64, PostGIS under emulation, 2026-11-30)                                                            | GitHub Actions                  |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| Format, lint (3 import contracts kept), type-check | PASS                                                                                                                    | Checks of the pull request head |
| Dependency licences                                | PASS: 493 packages (441 npm, 52 PyPI), 2 waived, 0 violations; `httpx2` moved from the tests to the API                 | Checks of the pull request head |
| Unit, property, contract, database tests           | PASS: 639 pytest with the database (coverage 98.4%), 21 Vitest                                                          | PostGIS service, mandatory      |
| Real data (manual, not in CI)                      | Trenord 2931 at Milano Centrale through NGINX: unchanged results on schedule, with the reason for the missing live data | Not run                         |
| End-to-end and accessibility                       | PASS: 10/10, desktop and mobile Chromium, axe WCAG 2.2 A/AA                                                             | Checks of the pull request head |
| Container stack                                    | PASS: migrate job, readiness, `GET /api/v1/live-feeds` empty through NGINX; the API image holds a CA store for HTTPS    | Smoke test extended             |

### Open problems

1. **No live source is authorized** (R-01, D-0025): the layer is validated on synthetic feeds only.
   Connecting `trenord-e015` needs the E015 contract and certification, its full terms (derived
   information, retention), its authentication scheme, and confirmation that its trip ids are those
   of the open Trenord timetable.
2. **Live estimates are the operator's** (R-22): RailSpot shows them as published, with their
   freshness, and does not validate them; platforms from live data are not read yet.
3. **Each API process polls on its own**: coordinate polling before running several processes.
4. **Carried over**: walking speeds (R-21), map quality (R-20), manual data refresh (Trenord from
   2026-12-13, OpenStreetMap when stations change; both need the Project Owner's go-ahead to
   download).
5. **Decisions awaiting the Project Owner**: D-0025, D-0022, D-0003, D-0010 (exceptions expiring on
   2027-01-31), D-0015, D-0016; Renovate is still not installed. Sprint 8 needs a choice (report).
6. Technical debt, scheduled: licences of container OS packages; OpenAPI breaking-change
   detection; rate limiting before any public deployment; image scanning and deployment workflows;
   OpenTelemetry metrics, including for the pollers; human review not enforced by rules.

### Review requested

- **Claude** — independent review of `git diff main...feat/s07-live-data-foundations`, with
  priority on: the propagation and consistency rules of `domain/live.py`; the wire reader and the
  rejection rules of `infrastructure/gtfs_realtime.py`; the fetcher's host, redirect, size and time
  limits; the poller's gate, backoff and circuit; that stale or synthetic data can never be served
  as live; the windows and bases of connections.
- **ChatGPT** — architectural supervision of ADR-0017, in particular the reading of GTFS-Realtime
  (calls without data, deleted trips), the freshness periods, and the choice for Sprint 8.
- **Project Owner** — approve Sprint 7 and choose the Sprint 8 option.

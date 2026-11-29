# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 5 — station digital twin (2026-11-29)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                                                                            |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 4 on 2026-11-29, decided to keep OpenStreetMap data in a separate layer (D-0041), allowed the extracts and asked to add Brescia; pull request #4 was merged. Plan and report: [`SPRINT_05.md`](../product/sprints/SPRINT_05.md).                                                                                                                                               |
| Objective     | The platforms and walkways of the pilot stations from OpenStreetMap, in a separate layer: platform edges as axes with the side of their track, walkway graphs with stairs, escalators and lifts, shortest and step-free walks between platforms, and their API resources.                                                                                                                                        |
| Branch        | `feat/s05-station-digital-twin`, merged into `main` on 2026-11-29 through pull request [AlexTesta00/railspot#5](https://github.com/AlexTesta00/railspot/pull/5) (rebase and merge) after the Project Owner approved the sprint.                                                                                                                                                                                  |
| Commit SHA    | Work baseline `628077d`; this handoff and the sprint report are `f048686`, the head of `main` after the merge. All seven pull-request checks passed on the branch head.                                                                                                                                                                                                                                          |
| Files changed | 48 files: the local plane, station layout and navigation graph of the domain, the OpenStreetMap adapter, codec, store and migration 0004, the station-layout use case and resources in `apps/api` with their tests and synthetic station, the regenerated contract and client, Brescia in the catalogue and coverage register, OpenStreetMap enabled, the CI smoke test, ADR-0015, and the guides and registers. |
| Decisions     | ADR-0015 (accepted); decision-log entries D-0041 to D-0045 ([`DECISIONS.md`](DECISIONS.md)); risk R-20.                                                                                                                                                                                                                                                                                                          |

### Tests executed

| Gate                                               | Local run (macOS arm64, PostGIS under emulation, 2026-11-29)                                                                              | GitHub Actions                  |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| Format, lint (3 import contracts kept), type-check | PASS                                                                                                                                      | Checks of the pull request head |
| Dependency licences                                | PASS; no new dependency                                                                                                                   | Checks of the pull request head |
| Unit, property, contract, database tests           | PASS: 470 pytest with the database, 21 Vitest                                                                                             | PostGIS service, mandatory      |
| Coverage                                           | Python 98% (domain 98–100%, station use cases 100%), web 100%                                                                             | Checks of the pull request head |
| Data and contract                                  | PASS: data files valid; `pnpm api:generate` leaves no diff                                                                                | Checks of the pull request head |
| Real data (manual, not in CI)                      | The eight extracts (4.9 MB) imported into the development database; real platforms and walks read through the API                         | Not run: CI has no extract      |
| End-to-end and accessibility                       | PASS: 10/10, desktop and mobile Chromium, axe WCAG 2.2 A/AA                                                                               | Checks of the pull request head |
| Container stack                                    | PASS: migrate job (26 sources, 8 stations), `/ready`, real platforms and a step-free walk at Riccione through NGINX, 422 and 404 problems | Smoke test extended             |
| Live data-source tests                             | NOT RUN by design: no live source exists                                                                                                  | NOT RUN                         |

### Open problems

1. **Data gate unchanged** for real-time status, platform assignment, formations and stopping
   positions (R-01, R-17, R-19): coach positions stay unknown at every real stop.
2. **Map quality** (R-20): walks are as reliable as OpenStreetMap; walks are missing between some
   tracks at Bologna and Roma, sides are unknown where tracks are not numbered, and nothing has
   been checked on site.
3. **Brescia's RINF identifier** is unknown until looked up; its other coverage entries follow
   the evidence at hand.
4. **Refreshing data is manual**: the Trenord timetable from 2026-12-13 (R-15) and the
   OpenStreetMap extracts when stations change; both need the Project Owner's go-ahead to
   download.
5. **Local environment**: PostGIS runs under emulation, and local commands sometimes wait many
   minutes outside the test session; CI is unaffected.
6. **Decisions awaiting the Project Owner**: D-0025 (data-acquisition track and legal opinion, which
   also confirms the OpenStreetMap layer), D-0022, and from Sprint 0 D-0003, D-0010 (exceptions
   expiring on 2027-01-31), D-0015, D-0016; Renovate is still not installed.
7. Technical debt, scheduled: licences of container OS packages; OpenAPI breaking-change
   detection; rate limiting before any public deployment; image scanning and deployment workflows;
   OpenTelemetry; human review not enforced by rules while the Project Owner is the only
   maintainer.

### Review requested

- **Claude** — independent review of `git diff main...feat/s05-station-digital-twin`, with
  priority on: the derivation rules of `infrastructure/osm.py` against ADR-0015 (platforms, axes,
  sides, walkways, the exclusion of track crossings); the local plane and its error bound; the
  graph search and its property tests; the separation of the OpenStreetMap layer; the provenance,
  attribution and display policy of the station resources; anything that could route a passenger
  across tracks or through a closed area.
- **ChatGPT** — architectural supervision of ADR-0015 and of the proposed Sprint 6 scope, in
  particular walking times without validated speeds.
- **Project Owner** — approve Sprint 5, decide the open items above, and install Renovate.

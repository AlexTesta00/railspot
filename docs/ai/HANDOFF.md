# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 8 — passenger flows (2026-11-30)

| Field         | Value                                                                                                                                                                                                                                                                                                  |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Context       | The Project Owner approved Sprint 7 on 2026-11-30 and chose option A, the passenger flows on the neutral style (D-0054); pull request #7 was merged. Plan and report: [`SPRINT_08.md`](../product/sprints/SPRINT_08.md).                                                                               |
| Objective     | The first passenger flows of the web application, in Italian, accessible and mobile-first, on the provisional neutral style: stations (coverage, platforms, walks), train runs with their live state, and the connections after an arrival, every value with its source or why it is unknown.          |
| Branch        | `feat/s08-web-flows`, pull request [AlexTesta00/railspot#8](https://github.com/AlexTesta00/railspot/pull/8), based on `main` at `2afc374`.                                                                                                                                                             |
| Commit SHA    | Work baseline `1b0fa32`; the closing commits follow it as the head of the pull request, whose checks validate the whole branch.                                                                                                                                                                        |
| Files changed | 55 files: the API layer, formats, shared components, views and routes of `apps/web` with their unit tests and synthetic fixtures, the Italian catalogue and neutral styles, the end-to-end flows with an accessibility helper, the e2e package linked to the API client, and the guides and registers. |
| Decisions     | D-0054 (approved); decision-log entries D-0055 to D-0057 ([`DECISIONS.md`](DECISIONS.md)).                                                                                                                                                                                                             |

### Tests executed

| Gate                                               | Local run (macOS arm64, PostGIS under emulation, 2026-11-30)                                                                                                                                                                              | GitHub Actions                  |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| Format, lint (3 import contracts kept), type-check | PASS                                                                                                                                                                                                                                      | Checks of the pull request head |
| Dependency licences                                | PASS: 493 packages, 2 waived, 0 violations; no new third-party dependency                                                                                                                                                                 | Checks of the pull request head |
| Unit, property, contract, database tests           | PASS: 639 pytest with the database (coverage 98.4%); 78 Vitest (web coverage 99.6% of statements)                                                                                                                                         | PostGIS service, mandatory      |
| End-to-end and accessibility                       | PASS: 20/20 in desktop and mobile Chromium; axe WCAG 2.2 A/AA on every page of the flows                                                                                                                                                  | Checks of the pull request head |
| Container stack                                    | PASS: the new routes served through NGINX under the CSP; Trenord 2931 and its connections at Milano Centrale rendered from the real stack in the browser, which led to the terminal and line fixes (covered by unit and end-to-end tests) | Smoke test unchanged            |

### Open problems

1. **No visual identity yet**: the flows use the provisional neutral style and routes; Claude
   Design's proposal needs the Project Owner's approval (design brief §8).
2. **English explanations**: the API's reasons and notices are English; the interface shows them
   only as technical details (D-0055). Machine-readable reasons would make every explanation
   Italian.
3. **No live source, platforms, formations or coach positions** (R-01, R-17, R-19): the flows show
   them as unknowns with their reasons.
4. **Not in this sprint**: maps (a tile provider has terms and costs to decide), geolocation, the
   installable application and offline use.
5. **Carried over**: walking speeds (R-21), map quality (R-20), live estimates (R-22), manual data
   refresh (Trenord from 2026-12-13); decisions D-0025, D-0022, D-0003, D-0010, D-0015, D-0016;
   Renovate not installed; the scheduled technical debt.

### Review requested

- **Claude** — independent review of `git diff main...feat/s08-web-flows`, with priority on: that
  no text reads as a guarantee and stale or missing live data are never shown as current; the
  outward rounding of ranges and the Italian time of every time; accessibility of the forms,
  live regions and headings; that synthetic answers stay in the tests.
- **Claude Design** — the identity, the information architecture and the wireframes of the three
  flows, from the design brief.
- **Project Owner** — approve Sprint 8 and choose the Sprint 9 option.

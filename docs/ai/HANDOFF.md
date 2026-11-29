# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 3 — train digital twin (2026-11-29)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                                          |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Context       | The Project Owner approved Sprint 2 on 2026-11-29; pull request #2 was merged. Plan and report: [`SPRINT_03.md`](../product/sprints/SPRINT_03.md).                                                                                                                                                                                                                             |
| Objective     | The geometric model of trains (cars, doors, units, formations, orientation, coach numbers), a rolling-stock catalogue holding only what lawful sources state, its first API resources, and the withholding of values RailSpot may not show.                                                                                                                                    |
| Branch        | `feat/s03-train-digital-twin`, pull request [AlexTesta00/railspot#3](https://github.com/AlexTesta00/railspot/pull/3), based on `main` at `207a7a0`.                                                                                                                                                                                                                            |
| Commit SHA    | Work baseline `7ba1ba6`; this handoff and the sprint report are committed on top of it as the head of the pull request, whose checks validate the whole branch.                                                                                                                                                                                                                |
| Files changed | 57 files: the rolling-stock and formation domain, the display policy, migration 0003, the catalogue's importer, repository and resources in `apps/api` with their tests, the regenerated contract and client, the web notices plugin, two JSON Schemas, the catalogue and a synthetic fixture in `data/`, NGINX and the CI smoke test, ADR-0013, and the guides and registers. |
| Decisions     | ADR-0013 (adopted); decision-log entries D-0033 to D-0037 ([`DECISIONS.md`](DECISIONS.md)); risk R-19.                                                                                                                                                                                                                                                                         |

### Tests executed

| Gate                                     | Local run (macOS arm64, PostGIS under emulation, 2026-11-29)                                                                                                                                                 | GitHub Actions                   |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------- |
| Format check (Prettier, Ruff)            | PASS                                                                                                                                                                                                         | Checks of the pull request head  |
| Lint (ESLint, Ruff, import contracts)    | PASS: 3 contracts kept                                                                                                                                                                                       | Checks of the pull request head  |
| Type-check (vue-tsc, tsc, mypy strict)   | PASS                                                                                                                                                                                                         | Checks of the pull request head  |
| Dependency licences                      | PASS: 493 packages (441 npm, 52 PyPI), 2 waivers, 0 violations; no new dependency                                                                                                                            | Checks of the pull request head  |
| Unit, property, contract, database tests | PASS: 344 pytest (API 294, tools 50), 21 Vitest (web 20, client 1)                                                                                                                                           | PostGIS service, mandatory       |
| Coverage                                 | Python 98% (gate 80%; domain and use cases 100%, domain gate 90%), web 100% (gate 75%)                                                                                                                       | Checks of the pull request head  |
| Build                                    | PASS, with the third-party notices of the 10 bundled packages                                                                                                                                                | Checks of the pull request head  |
| Data and contract                        | PASS: 6 data files valid; `pnpm api:generate` leaves no diff                                                                                                                                                 | Checks of the pull request head  |
| End-to-end and accessibility             | PASS: 10/10, desktop and mobile Chromium, axe WCAG 2.2 A/AA                                                                                                                                                  | Checks of the pull request head  |
| Container stack                          | PASS: migrate job (25 sources, 7 stations, 42 coverage entries, 7 rolling-stock types), `/ready`, RINF identifiers withheld, rolling-stock resources and 404 problem details, notices as UTF-8 through NGINX | Smoke test extended              |
| Real timetables (manual, not in CI)      | Not re-run: the importers did not change                                                                                                                                                                     | Not run: CI uses synthetic feeds |
| Live data-source tests                   | NOT RUN by design: no live source exists                                                                                                                                                                     | NOT RUN                          |

### Open problems

1. **Data gate unchanged**: no lawful source for real-time status, platform assignment or train
   formation (R-01); the API returns platforms as explicit unknowns.
2. **No real train geometry** (R-19): Wikidata identifies the seven types but gives one overall
   length (ETR 610) and no car or door data. Real geometry needs the legal opinion and the requests
   of D-0025, or measurements on site; the model is validated on synthetic formations only.
3. **Timetable refresh is due**: the Trenord file covers service dates until 2026-12-12. The
   procedure of [`CONTRIBUTING.md`](../../CONTRIBUTING.md) §7 must be followed from 2026-12-13
   (R-15); the download is a manual step that needs the Project Owner's go-ahead.
4. **One number, several runs** (R-18): lookups return lists; the interface must let passengers
   choose.
5. **Local environment and database roles**: PostGIS runs under emulation on Apple Silicon; one
   superuser serves development and CI until the hosting decision brings least-privilege roles.
6. **Decisions awaiting the Project Owner**: D-0025 (data-acquisition track and legal opinion, now
   the gate for real geometry), D-0022 (dependency licence policy), and from Sprint 0 D-0003,
   D-0010 (exceptions expiring on 2027-01-31), D-0015, D-0016.
7. **Renovate is still not active**: the Project Owner must install the Renovate GitHub App.
8. **Release**: the scheduled release of Sunday 2026-11-29 at 18:17 publishes what `main` holds
   then (Sprints 1 and 2, and Sprint 3 if it is approved and merged before), as the approved
   release process foresees.
9. Technical debt, scheduled: licences of container OS packages; OpenAPI breaking-change
   detection; rate limiting before any public deployment; image scanning and deployment workflows
   (hosting ADR); OpenTelemetry.
10. Human review is still not enforced by rules (required approvals: 0) while the Project Owner is
    the only maintainer; the repository is public (ADR-0008).

### Review requested

- **Claude** — independent review of `git diff main...feat/s03-train-digital-twin` following the
  review protocol, with priority on: the formulas and conventions of ADR-0013 against
  `domain/rolling_stock.py`, `domain/formation.py` and their property tests; the display policy on
  every resource (values withheld, attributions only for values shown, runs left out); the
  catalogue built from Wikidata (every value traceable to the documented request, every unknown
  with its reason, nothing invented); migration 0003 and the `jsonb` handling; the third-party
  notices plugin (completeness, failure when a licence text is missing).
- **ChatGPT** — architectural supervision of ADR-0013 (coordinates, sides, orientation, reversal,
  limits) and of the proposed Sprint 4 scope, in particular an uncertainty model without validated
  data.
- **Project Owner** — approve Sprint 3, decide the open items above (first of all D-0025), and
  install Renovate.

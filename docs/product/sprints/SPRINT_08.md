# Sprint 8 — Passenger flows on the neutral style

- Start: 2026-11-30, after the Project Owner approved Sprint 7 and chose option A of its report
  (D-0054).
- Goal: the first passenger flows of the web application, in Italian, accessible and mobile-first,
  on the provisional neutral style: finding a station and seeing its coverage, platforms and walks;
  finding a train run with its stops and live state; and seeing the connections after an arrival,
  with their windows, walks, margins and states. Every value shows its source or why it is unknown.
- Design: no visual identity is approved, so the neutral styles of
  [`base.css`](../../../apps/web/src/styles/base.css) stay, and the routes are a provisional
  information architecture; the identity and structure proposed by Claude Design replace them once
  the Project Owner approves them ([design brief](../../design/DESIGN_HANDOFF.md)).
- Data limits: the flows show what the API serves today. Platforms, formations, coach positions and
  live data have no authorized source, so the flows show those as unknowns with their reasons.
- Out of scope: maps with third-party tiles (a tile provider has terms and costs to decide),
  geolocation, the installable application (PWA), coach positions, accounts.
- Branch: `feat/s08-web-flows`, merged into `main` through one pull request.
- Status: **completed and approved by the Project Owner on 2026-11-30**; merged into `main`
  through pull request [AlexTesta00/railspot#8](https://github.com/AlexTesta00/railspot/pull/8).

## Rules for this sprint

- All text is Italian and comes from the i18n catalogue; times are shown in Italian time
  (Europe/Rome), whatever the device's time zone.
- Every railway value is shown with its source, or with the reason it is unknown; the attributions
  of each answer are visible wherever its data are shown.
- Nothing reads as a guarantee: connection states are explained, the notice of each answer is
  shown, no countdown suggests running, and stale live data are marked as such.
- Every screen defines its loading, success, partial, unknown, empty and error states.
- End-to-end tests use synthetic API answers declared as such, kept in the tests; no real or
  invented railway data appear in the application.
- Accessibility is checked automatically (axe, WCAG 2.2 A and AA) and by keyboard paths; no
  compliance is claimed.

## Tasks

### S08-C01 — Close the Sprint 7 handoff

- Commit: `docs(ai): record the sprint 7 approval and merge`.

### S08-C02 — Plan the sprint

- Objective: this document and decision D-0054.
- Commit: `docs(product): plan sprint 8 passenger flows`.

### S08-C03 — API layer and shared states

- Objective: typed calls to the generated client with time limits, mapped to outcomes the views
  handle (result, not found, invalid query, unavailable); Italian formats of times, dates,
  durations and distances; shared components for sourced values, unknown reasons, provenance,
  attributions, notices, and the loading, empty and error states; the provisional routes and the
  navigation.
- Commit: `feat(web): add the API layer and the shared result states`.

### S08-C04 — Stations

- Objective: station search by name; a station page with its coverage per data dimension, its
  platforms (track, length, side of the track, or why unknown) and the walk between two platforms,
  optionally step-free.
- Commit: `feat(web): add station search and station pages`.

### S08-C05 — Train runs

- Objective: search by number and date; each run with its stops and scheduled times and its live
  state (expected times when fresh, marked when stale, otherwise the reason there is none); "date
  not covered" kept apart from "no such train".
- Commit: `feat(web): show train runs with their live state`.

### S08-C06 — Connections

- Objective: number, date, station and window; each arrival with its connections: the windows and
  the times they use, the walk, walking time and margin as ranges, the state with its explanation,
  cancelled and skipped departures, and the notice of the answer.
- Commit: `feat(web): show the connections after an arrival`.

### S08-C07 — End-to-end and accessibility

- Objective: the flows end to end on synthetic API answers, axe on every page, keyboard paths, the
  mobile viewport, and the real API without a database for the unavailable state.
- Commit: `test(e2e): cover the passenger flows`.

### S08-C08 — Report and handoff

- Commit: `docs(ai): add the sprint 8 report and handoff`.

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                         | Outcome                                                                                                                                       | Commits             |
| ------- | ---------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------- |
| S08-C01 | Close the Sprint 7 handoff   | Approval, option A, merge and commit references on `main` recorded                                                                            | `f3140ba`           |
| S08-C02 | Plan the sprint              | This plan and decision D-0054                                                                                                                 | `fd702ee`           |
| S08-C03 | API layer and shared states  | Time-limited calls mapped to outcomes; Italian formats; components for states, unknowns, provenance and credits                               | `5da8c08`           |
| S08-C04 | Stations                     | Search by name; station page with coverage, platforms and walks; requests that never let a slow earlier answer win                            | `7019b13`           |
| S08-C05 | Train runs                   | Search by number and date; stops, scheduled times and live state; "not covered" kept apart from "no such train"                               | `573d2d8`           |
| S08-C06 | Connections                  | Station chosen by name; windows and the times they use; walk, walking time and margin as ranges; states explained; home and navigation        | `275b049`           |
| S08-C07 | End-to-end and accessibility | Flows on synthetic answers in desktop and mobile Chromium, axe on every page, keyboard choice of a station, unavailable state on the real API | `0467a61`           |
| —       | Real-data check              | Terminal stops shown as timetables show them; the line of departing trains named                                                              | `33d130c`           |
| S08-C08 | Report and handoff           | Decisions D-0055 to D-0057, design brief and registers updated, this report, the handoff, the pull request                                    | the closing commits |

### Deviations from the plan

- Routes and navigation entries arrived with each view rather than all with the shared layer, so
  that every commit leads only to pages that exist.
- The API lists no stations without a query, so the connection form finds the station of the change
  by name and lets the passenger choose it; a station page links to the connections with its
  station already chosen.
- The side of the track of a platform is not shown: it is relative to the map's axis, which a
  passenger cannot see, and the design brief asks not to rely on left and right.
- The synthetic answers are shared by the unit and end-to-end tests; the end-to-end package links
  the API client for their types.

## What the work showed

- **The API explains itself in English.** Unknown reasons and notices are free English text, so
  the interface says each unknown in Italian from the field or the outcome and keeps the API's
  words as a marked technical detail (D-0055). Machine-readable reasons would let the interface
  say why in Italian.
- **Composing text in templates is fragile.** Adjacent parts lost their spaces ("08:20partenza");
  every multi-part text is now composed in the script and covered by a test.
- **The real stack confirmed the flows and corrected two details.** Through NGINX, Trenord 2931 on
  2026-12-01 shows its eight stops in Italian time with the reason it has no live data, and its
  eight departures within 30 minutes at Milano Centrale match the API (five "depend", three
  "fit"); the first and last stops showed an arrival and a departure at the same time, and the
  departing trains had no destination in the timetable, so terminals now show one time and
  departures name their line (local check, not in CI).
- **Honest rounding needs care.** Ranges are rounded outwards so that they still contain their
  values, and a negative zero never shows as "-0 min".

## Problems found and solved during the sprint

| Problem                                                                   | Resolution                                                      |
| ------------------------------------------------------------------------- | --------------------------------------------------------------- |
| Adjacent template parts lost their spaces                                 | Texts composed in the script and joined with separators; tested |
| Ranges rounded to "-0 min"                                                | Negative zero normalised                                        |
| "Today" taken from the device's time zone                                 | Today is taken in Italy                                         |
| A type exported from a single-file component was invisible to linting     | The type moved to a module of its own                           |
| End-to-end selectors were ambiguous ("Dal binario" contains "Al binario") | Exact accessible names in the tests                             |
| A commit body line read as a footer by commitlint                         | Reworded before publishing                                      |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 9

The roadmap's Sprint 9 builds a statistical baseline from observations, which need passengers'
contributions with consent and therefore personal-data decisions. Two options for the Project
Owner:

| Option                     | Content                                                                                                                                                                                                                           |
| -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A. Observation foundations | The model of passenger observations (where a coach stopped, which platform, the delay), consent and privacy by design, a reviewed storage and retention, validated on synthetic observations; it needs decisions on personal data |
| B. Hardening first         | Machine-readable reasons so that every explanation is Italian, the last result kept visible offline with its age, rate limiting, OpenAPI breaking-change detection and OpenTelemetry metrics                                      |

The Project Owner approved Sprint 8 and chose option A on 2026-11-30.

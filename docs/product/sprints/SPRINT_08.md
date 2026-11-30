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
- Status: **in progress.**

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

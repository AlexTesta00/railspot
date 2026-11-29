# Sprint 6 — Transfer engine

- Start: 2026-11-29, after the Project Owner approved Sprint 5.
- Goal: connections at a station between scheduled runs, with the walking distance from the
  station layer, walking times and margins as intervals from documented walking speeds, explicit
  states and never a guarantee; the acceptance scenario AS-001 worked through; a connection
  resource.
- Data limits ([ADR-0010](../../architecture/adr/0010-data-source-strategy-for-the-pilot.md)):
  timetables come from Trenord only; the platform of a run is unknown, so a walk is bounded over
  every pair of platforms of the station; there is no real-time source, so delays are unknown.
- Walking speeds: the design speeds of the U.S. Manual on Uniform Traffic Control Devices, 2009
  edition, §4E.06 (3 ft/s, 0.9144 m/s, for slower pedestrians; up to 4 ft/s, 1.2192 m/s), read on
  2026-11-29 from the FHWA site. They are a documented assumption for walking on the level, not a
  model validated for Italian stations.
- Branch: `feat/s06-transfer-engine`, merged into `main` through one pull request.
- Status: **in progress.**

## Rules for this sprint

- A connection is never "guaranteed": every answer is on schedule, says that delays are unknown,
  and states its margin as an interval with how it was obtained.
- Walking times cover walking on the level at the documented speeds; time on stairs, escalators
  and lifts, and waiting for lifts, is not included, and the answer says so.
- Where an input is missing (a station without a layout, a run without a scheduled time), the
  result is an explicit unknown with its reason.
- The acceptance scenario's trains are reported by the Project Owner and simulated: they stay in
  their fixture and are never presented as real.

## Tasks

### S06-C01 — Close the Sprint 5 handoff

- Commit: `docs(ai): record the sprint 5 approval and merge`.

### S06-C02 — Plan the sprint

- Objective: this document.
- Commit: `docs(product): plan sprint 6 transfer engine`.

### S06-C03 — Walking-speed assumption

- Objective: the MUTCD design speeds as sourced reference data, with a registry entry and a record
  in the source study; the importer and the API read them like every reference value.
- Commit: `feat(data): add the walking-speed assumption`.

### S06-C04 — Transfer model

- Objective: pure functions for walking-time intervals from a distance interval and the speed
  range, margins of a connection as intervals, and its state: it fits on schedule whatever the
  platforms, it depends on the platforms, or it is too short even between the nearest platforms;
  the range of walks between any two platforms of a station.
- Acceptance: formulas documented; property tests (monotonicity in the window, the distances and
  the speeds; containment).
- Commit: `feat(transfer): compute walking times and connection margins as intervals`.

### S06-C05 — Connections from the timetables

- Objective: the timetable stops of a catalogue station (a documented matching rule), and the
  departures from them in a window after an arrival, from the imported timetables.
- Acceptance: database tests on synthetic feeds; the rule is tested on the real Trenord stops by
  hand.
- Commit: `feat(api): find the departures that connect with an arrival`.

### S06-C06 — Acceptance scenario AS-001

- Objective: the scenario worked through with the real walk between its platforms at Milano
  Centrale and the documented speeds, stating what is simulated and what is missing.
- Commit: `docs(product): work through acceptance scenario AS-001`.

### S06-C07 — Connection resource

- Objective: `GET /api/v1/connections` for an arriving run at a station: the departures in the
  window, each with its scheduled time, walking distance and time, margin and state, with
  provenance and attributions; contract and client regenerated.
- Commit: `feat(api): expose the connections at a station`.

### S06-C08 — Report and handoff

- Commit: `docs(ai): add the sprint 6 report and handoff`.

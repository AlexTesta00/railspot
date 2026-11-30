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
- Status: **completed on 2026-11-29 and approved by the Project Owner on 2026-11-30**; merged into
  `main` through pull request [AlexTesta00/railspot#6](https://github.com/AlexTesta00/railspot/pull/6).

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

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                            | Outcome                                                                                               | Commits              |
| ------- | ------------------------------- | ----------------------------------------------------------------------------------------------------- | -------------------- |
| S06-C01 | Close the Sprint 5 handoff      | Approval, merge and commit references on `main` recorded                                              | `5fb79c5`            |
| S06-C02 | Plan the sprint                 | This plan, with the walking-speed source read beforehand                                              | `6536022`            |
| S06-C03 | Walking-speed assumption        | MUTCD 2009 design speeds, registry entry `fhwa-mutcd`, study and licence row                          | `afa34ab`            |
| S06-C04 | Transfer model                  | Walking times, margins and states as intervals; property tests; walks between every pair of platforms | `9bdadc4`            |
| S06-C05 | Connections from the timetables | Departures by stop, date and time; stops matched to catalogue stations                                | `3ed36c0`            |
| S06-C06 | Acceptance scenario AS-001      | Worked through with the real Milano Centrale layout; fixture updated (Brescia in the catalogue)       | `a050e11`            |
| S06-C07 | Connection resource             | `GET /api/v1/connections`; contract and client regenerated; smoke test                                | `3ed36c0`, `4582121` |
| S06-C08 | Report and handoff              | ADR-0016, decisions D-0046 to D-0048, risk R-21, this report, the handoff and the pull request        | the closing commits  |

### Deviations from the plan

- The walking-speed assumption lives as a sourced constant of the application with its registry
  entry, not as a reference data file: two figures did not justify a table and an importer.
- S06-C05 and S06-C07 share one commit: the use case and the resource were tested together.
- Added during the sprint: the walk's upper bound adds both platform lengths. Working through
  AS-001 showed that the shortest walk between two platforms (48.9 m at Milano Centrale) ignores
  where the coaches stop, up to 767.8 m.

## What the work showed

- **Platforms decide most connections.** At Milano Centrale, Trenord 2931 (RE51) arrives at 10:07
  on 2026-12-01 and eight departures follow within 30 minutes; with the platforms unknown the walk
  spans 0 to 991 m, so connections of 13 and 18 minutes "depend" and one of 27 minutes "fits"
  (local check, not in CI).
- **AS-001 fits on schedule with the reported platforms**: 1.0 to 14.3 minutes of margin out of
  15, one minute in the worst case of the far ends of platforms 16 and 13 at 3 feet per second.
- **Primary sources for walking speeds are scarce in readable form**: the pedestrian literature's
  1.34 m/s (Weidmann, 1993) was found only second-hand, and the U.S. transit capacity manual only
  as page images; the MUTCD could be read and cited directly.

## Problems found and solved during the sprint

| Problem                                                       | Resolution                                                                  |
| ------------------------------------------------------------- | --------------------------------------------------------------------------- |
| The shortest walk between platforms understated connections   | Upper bound adding both platform lengths (ADR-0016)                         |
| `3 × 0.3048` is not exactly 0.9144 in floating point          | The converted figures written exactly, with their conversion                |
| The last stop of a GTFS trip usually has a departure time too | Arrivals found by sequence, not by a missing departure, in the manual check |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 7 — live data

The roadmap's Sprint 7 needs authorized live sources, and none exists (D-0025). Two options for the
Project Owner:

| Option                                     | Content                                                                                                                                                            |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A. Live-data foundations                   | Provider contract for live updates, freshness and staleness states, fallback to schedule, cache, all on synthetic feeds, ready for a source when one is authorized |
| B. Web experience first (roadmap Sprint 8) | The approved Claude Design integration: station, platform, walk and connection views in Italian, accessible, mobile-first, with the provenance and the notices     |

The Project Owner approved Sprint 6 and chose option A on 2026-11-30.

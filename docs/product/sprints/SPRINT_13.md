# Sprint 13 — Step-by-step walks

- Start: 2026-11-30, after the Project Owner approved Sprint 12 and chose option A of its report
  (D-0080).
- Goal: a walk between two platforms comes with its steps, from the OpenStreetMap walkway graph
  RailSpot already holds (walkways, stairs, escalators and lifts, with their lengths, the
  direction of stairs and escalators and the underpasses and overpasses), and the station page
  shows them as the approved screen does; the steps are checked on the eight pilot stations.
- Why: of the screens to come, the step-by-step walk is the only one whose data already exist
  (Sprint 12 report).
- Out of scope: walking times per step (the pace stays an unvalidated assumption, D-0047), floors
  and levels (mapped in three stations only), platform sectors and landmarks, maps.
- Branch: `feat/s13-walk-steps`, merged into `main` through one pull request.
- Status: **in progress.**

## Rules for this sprint

- A step says only what the map says: a direction of stairs only where `incline` gives it, an
  underpass or overpass only where `tunnel` or `bridge` does; otherwise the step is plain.
- Steps add up to the walk: their lengths sum to its length, and nothing is invented between them.
- No walking time per step, no "safe" or "guaranteed", never a route across tracks (ADR-0015).
- Layouts stored before the change still read; the pilot stations are re-imported from the extracts
  already on the developer's machine, with no new download.

## Tasks

### S13-C01 — Close the Sprint 12 handoff

- Commit: `docs(ai): record the sprint 12 approval and merge`.

### S13-C02 — Plan the sprint

- Objective: this document and decision D-0080.
- Commit: `docs(product): plan sprint 13 step-by-step walks`.

### S13-C03 — What the map says about each stretch

- Objective: the import keeps, for each stretch of walkway, whether it goes up or down
  (`incline`) and whether it is an underpass or an overpass (`tunnel`, `bridge`); the stored layout
  gains a version that keeps them, and the earlier version still reads.
- Commit: `feat(stations): keep the incline and the passage of each walkway`.

### S13-C04 — Steps of a walk

- Objective: the steps of a walk, in the domain: walking (with its length, the platform it runs
  along or the underpass or overpass it crosses), stairs and escalators (with their direction),
  and lifts; short connections absorbed so that every step means something; property tests that
  the steps add up to the walk.
- Commit: `feat(stations): describe a walk step by step`.

### S13-C05 — Steps in the API

- Objective: the walk resource returns its steps; the contract and the client follow.
- Commit: `feat(api): return the steps of a walk`.

### S13-C06 — Steps on the station page

- Objective: the walk finder shows the numbered steps in Italian, as on the approved screen.
- Commit: `feat(web): show a walk step by step`.

### S13-C07 — Check on the pilot stations

- Objective: the eight pilot stations re-imported; the steps of a sample of walks read and
  compared with the map; what they show recorded in the report.

### S13-C08 — Report and handoff

- Objective: the ADR, the registers, this report, the handoff and the pull request.
- Commit: `docs(ai): add the sprint 13 report and handoff`.

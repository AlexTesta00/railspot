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
- Status: **completed and approved by the Project Owner on 2026-11-30**; merged into `main`
  through pull request [AlexTesta00/railspot#13](https://github.com/AlexTesta00/railspot/pull/13).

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

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                                 | Outcome                                                                                                                                                      | Commits              |
| ------- | ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------- |
| S13-C01 | Close the Sprint 12 handoff          | Approval, option A, merge and commit references on `main` recorded; the roadmap gave Sprint 13 to the step-by-step walks                                     | `bb46c3e`            |
| S13-C02 | Plan the sprint                      | This plan and decision D-0080                                                                                                                                | `141228b`            |
| S13-C03 | What the map says about each stretch | Incline and passage kept per arc; stored layouts in version 2, version 1 still read (D-0081)                                                                 | `021bfd1`            |
| S13-C04 | Steps of a walk                      | Walks, stairs and escalators with their direction, lifts taken; links under 10 m joined; property tests that the steps add up to the walk (D-0082, ADR-0024) | `f75151c`            |
| S13-C05 | Steps in the API                     | The walk resource returns its steps; lifts counted as taken; the contract and the client follow                                                              | `0244777`            |
| S13-C06 | Steps on the station page            | Numbered steps in Italian as on the approved screen, the arrival, where the walk starts; tracks on the same platform said so                                 | `9626cd7`, `456e907` |
| S13-C07 | Check on the pilot stations          | The eight layouts re-imported from the extracts on the developer's machine; 38 walks read (below); the map gaps they showed recorded in R-20                 | `00afe66`            |
| S13-C08 | Report and handoff                   | This report, the handoff, the registers and the pull request                                                                                                 | `00afe66`            |

### Deviations from the plan

- **Tracks on the same platform** have a walk of no step; the station page now says so (an
  addition found during the check).

## Check on the pilot stations

Walks read on 2026-11-30 from the re-imported layouts (OpenStreetMap, unverified on site),
shortest and step-free, between the first and last tracks, the first two, and a middle track and
the last: 38 walks, 112 steps, 15 of stairs or escalators of which 8 with a direction, 23 walks
through an underpass or over an overpass, 28 lifts.

| Station          | Walk            | Steps as the page shows them                                                           |
| ---------------- | --------------- | -------------------------------------------------------------------------------------- |
| Roma Termini     | 1 → 2, 32 m     | Scendi le scale · 14 m nel sottopassaggio · Sali le scale                              |
| Rimini           | 1 → 7, 58 m     | Prendi l'ascensore · 48 m nel sottopassaggio · Prendi l'ascensore                      |
| Brescia          | 1 → 16, 112 m   | Prendi l'ascensore · 104 m nel sottopassaggio · Prendi l'ascensore                     |
| Firenze S.M.N.   | 4 → 16, 114 m   | Scendi le scale · 101 m nel sottopassaggio · Prendi le scale (no direction on the map) |
| Milano Centrale  | 1 → 24, 547 m   | Cammina per 547 m (along the head of the platforms)                                    |
| Napoli Centrale  | 1 → 2, 42 m     | Prendi le scale · 19 m nel sottopassaggio · Prendi le scale                            |
| Napoli Centrale  | 13 → 25, 3578 m | Along seven platforms, end to end: a gap in the map, not a walk to follow              |
| Bologna Centrale | 1 → 2           | No walk: the map connects no walkway between the platforms checked                     |

## What the work showed

- **Through stations read as the screen was drawn**: down the stairs, through the underpass, up
  the stairs, or by lift where the map has one.
- **The map gives the direction of about half the stairs** in the sample; the others are just
  "taken", never guessed.
- **The shortest walk takes lifts where they make it shortest** (Brescia, Rimini), even when stairs
  exist: the graph weighs length, not the wait at a lift.
- **The steps expose gaps in the map**: a 3.6 km walk along seven platforms at Napoli Centrale and
  no walk at all at Bologna Centrale. Length alone hid how wrong the first is; a check of each walk
  against the distance between its platforms would catch it.

## Problems found and solved during the sprint

| Problem                                                                     | Resolution                                                                |
| --------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| Layouts stored before the change have no incline or passage                 | Version 2 of the stored layout; version 1 still reads, with neither known |
| A lift at either end of a walk that goes on along the platform is not taken | The rule looks at whether the walk continues along the platform           |
| The local plane gives 8 m as 7.9999999996 m                                 | The tests compare rounded lengths                                         |
| The generated client requires the steps in the web fixtures                 | The synthetic walk gained steps consistent with its counts                |
| Two tracks on one platform gave an empty walk                               | The station page says they share the platform                             |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 14

| Option                          | Content                                                                                                                                                                                                                                   |
| ------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A. Plausible walks              | Each walk checked against the distance between its platforms, with the bound to agree; a walk the map makes implausible answered as unknown with its reason; a report of the gaps per pilot station, to contribute fixes to OpenStreetMap |
| B. Accounts (roadmap Sprint 14) | Authentication through an established provider (a provider and cost decision), profile and preferences such as step-free walks and walking pace, consent records                                                                          |

The Project Owner approved Sprint 13 and chose option A on 2026-11-30.

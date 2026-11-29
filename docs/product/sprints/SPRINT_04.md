# Sprint 4 — Geometric prediction

- Start: 2026-11-29, after the Project Owner approved Sprint 3.
- Goal: the geometric engine that places a formation along a platform (every car and door, with
  the uncertainty its stopping position carries and the alternatives that are not known), its
  mathematical validation, and a prediction resource for a stop of a train run.
- Data limits ([ADR-0010](../../architecture/adr/0010-data-source-strategy-for-the-pilot.md),
  risks R-01, R-17 and R-19): no source RailSpot may use publishes the formation of a real run, its
  platform, the geometry of that platform or where trains stop along it. The engine is validated on
  synthetic data, declared as such, and the prediction resource answers every real stop with
  explicit unknowns and their reasons.
- Branch: `feat/s04-geometric-prediction`, merged into `main` through one pull request.
- Status: **completed and approved by the Project Owner on 2026-11-29**; merged into `main`
  through pull request [AlexTesta00/railspot#4](https://github.com/AlexTesta00/railspot/pull/4).

## Rules for this sprint

- Every position is in metres along the axis of a platform edge, from its start; formulas, sign
  conventions, assumptions and limits are documented with the code and in the validation note.
- Uncertainty is stated as intervals that bound where a car or door may be and where it certainly
  is, and as enumerated alternatives. No probability, percentage or confidence level is computed
  or shown: no model has been built and validated for that ([`AGENTS.md`](../../../AGENTS.md) §5).
- No default tolerance: the engine uses only the stopping range its input states.
- Synthetic platforms, stopping positions and formations live only in fixtures that state
  `"nature": "synthetic"` and in the tests.

## Tasks

### S04-C01 — Close the Sprint 3 handoff

- Objective: the approval, the merge of pull request #3 and the commit references on `main`.
- Commit: `docs(ai): record the sprint 3 approval and merge`.

### S04-C02 — Plan the sprint

- Objective: this document.
- Commit: `docs(product): plan sprint 4 geometric prediction`.

### S04-C03 — Platform axis

- Objective: closed intervals of positions in metres, and a platform edge as a one-dimensional axis
  with its usable length and its lettered sectors.
- Acceptance: invalid axes are rejected at construction (length, sectors beyond the platform,
  overlapping or unordered sectors, repeated labels).
- Stopping marks are not modelled: no source states where they are or which trains they apply to
  (R-17). The engine takes the stopping position itself as an input.
- Commit: `feat(domain): model platform axes and their sectors`.

### S04-C04 — Geometric engine

- Objective: place every car and door of a formation along a platform from a stopping position,
  the range of positions of the train's front and its direction of travel, with the sectors they
  fall in and whether they are on the platform.
- Acceptance: pure functions with documented formulas; property tests for exact stops (cars end to
  end), translations, the opposite direction as a mirror image, and the agreement between the
  reversal of ADR-0013 and the placement.

### S04-C05 — Initial uncertainty

- Objective: the possible and the certain positions of every car and door over the stopping range,
  and alternative hypotheses (for example the direction of arrival or a unit's orientation)
  summarised per coach as a union and an intersection, without weights.
- Acceptance: property tests for the width of the intervals, containment of every stop in the
  range, monotonicity in the range, and the coach summaries.
- Commit (S04-C04 and S04-C05, one module):
  `feat(prediction): place formations along platforms with interval uncertainty`; the shared test
  helpers move first in `test(domain): share the train-geometry test helpers`.

### S04-C06 — Mathematical validation

- Objective: an ADR for the placement and its uncertainty, a validation note with the formulas,
  units, sign conventions, assumptions, limits and references, and a synthetic worked example
  computed by hand and checked by the tests.
- Commits: `test(data): add a synthetic placement fixture with a worked example`,
  `docs(architecture): document and validate the geometric engine`.

### S04-C07 — Prediction resource

- Objective: `GET /api/v1/coach-positions` for a train number, a service date and a stop: for each
  run that calls there, the coach positions as a sourced value computed by the engine from sourced
  inputs (formations, stopping positions, platform), or an unknown that gives the missing inputs'
  reasons; contract and client regenerated.
- Acceptance: every real stop answers with explicit unknowns, since no adapter exists for any
  input; with synthetic inputs, injected only by the tests, the answer matches the engine; inputs
  of sources not authorized for display are withheld; attributions follow the inputs shown. The
  registry gains an entry for the engine, the source of the computed positions.
- Commits: `feat(data): register the geometric engine as a source`,
  `feat(api): expose coach positions at a stop`.

### S04-C08 — Report and handoff

- Commit: `docs(ai): add the sprint 4 report and handoff`.

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                       | Outcome                                                                                                                                                                            | Commits                         |
| ------- | -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| S04-C01 | Close the Sprint 3 handoff | Approval, merge and commit references on `main` recorded                                                                                                                           | `8e7e960`                       |
| S04-C02 | Plan the sprint            | This plan                                                                                                                                                                          | `8c22b85`                       |
| S04-C03 | Platform axis              | Closed intervals with hull and union; platform edges with usable length and sectors; invalid axes rejected                                                                         | `13db5f1`                       |
| S04-C04 | Geometric engine           | Cars and doors placed from the stopping range and the direction of travel, with their sectors and reach; property tests for exact stops, translations, mirror images and reversals | `1ae666c`, `051a518`            |
| S04-C05 | Initial uncertainty        | Possible and certain positions; hypotheses summarised per coach without weights; property tests for widths, containment, monotonicity and summaries                                | `051a518`                       |
| S04-C06 | Mathematical validation    | ADR-0014, the validation note and a synthetic worked example checked by the tests                                                                                                  | `f053648`, `6a9bf49`            |
| S04-C07 | Prediction resource        | `GET /api/v1/coach-positions`, the registry entry of the engine, contract and client regenerated, smoke test                                                                       | `e0a7a3b`, `107bbff`, `912b685` |
| S04-C08 | Report and handoff         | Decisions D-0038 to D-0040, the design brief, this report, the handoff and the pull request                                                                                        | `9b57f7d`                       |

### Deviations from the plan

- Stopping marks and the side of the track the platform lies on are not modelled, as the plan
  anticipated: no source describes the marks, and the side belongs to the station model. Doors
  keep their sides relative to the direction of travel.
- S04-C04 and S04-C05 share one module and one commit; the shared test helpers moved first
  (`1ae666c`).
- Added: the container smoke test reads the new resource (`912b685`).

## What the work showed

- **The direction of arrival matters as much as the stopping range.** In the worked example, with
  the direction unknown, only coach 2 has a certain place (43–46 m along the platform); every other
  coach has two separate stretches where it may be. Knowing which way a train enters a platform,
  for example from the previous stop and the station's track layout, removes half of the
  hypotheses.
- **A real run answers honestly.** Against the imported Trenord timetable, number 2153 on
  2026-12-01 (line RE11) at Milano Centrale answers with an unknown that lists the three missing
  inputs (local check, not in CI).
- **The full quality gate runs in about 20 s locally**; the ten-minute run seen in Sprint 3 did
  not recur.

## Problems found and solved during the sprint

| Problem                                                                                                                                                                    | Resolution                                                                                                       |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| When the stopping range is exactly as wide as a car, its certain positions shrink to one position, which rounding can lose in one direction of travel and not in the other | The property tests treat a single position and none as equal within 10⁻⁹ m; the validation note states the limit |
| Test modules cannot import each other in pytest's importlib mode                                                                                                           | Shared helpers in `apps/api/tests/train_testing.py`, found through pytest's `pythonpath`                         |
| The local Compose database holds a timetable imported by hand, which CI's does not                                                                                         | The smoke test checks the stop and the empty results, not the timetables                                         |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 5 — station digital twin (not started)

OpenStreetMap is the only source RailSpot may use for platform and station geometry today (ODbL,
not yet enabled). Using it for a stored, derived database raises the share-alike question of
risk R-02, a licensing decision for the Project Owner before the sprint starts.

| ID      | Task                                                                                                                                            |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| S05-C01 | Close the Sprint 4 handoff                                                                                                                      |
| S05-C02 | Plan the sprint, with the Project Owner's decision on OpenStreetMap's share-alike terms                                                         |
| S05-C03 | A documented, manual OpenStreetMap extract for the pilot stations and its importer, with attribution and refresh procedure, like the timetables |
| S05-C04 | PostGIS model of platforms, platform edges and tracks: usable length, sectors where mapped, and the side of the track                           |
| S05-C05 | Platform edges as the platform input of the coach positions (still without platform assignment or stopping positions)                           |
| S05-C06 | Navigation graph of the pilot stations (walkways, stairs, lifts, ramps) with accessibility attributes as sourced values                         |
| S05-C07 | Shortest and accessible paths as pure functions over the graph, with property tests                                                             |
| S05-C08 | Station resources for platforms and paths                                                                                                       |
| S05-C09 | Report and handoff                                                                                                                              |

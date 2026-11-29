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
- Status: **in progress.**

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

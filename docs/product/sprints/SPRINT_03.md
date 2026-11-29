# Sprint 3 — Train digital twin

- Start: 2026-11-29, after the Project Owner approved Sprint 2.
- Goal: the geometric model of trains — vehicles, cars, doors, units, formations, orientation and
  coach numbers — that the prediction engine of Sprint 4 builds on; a rolling-stock catalogue that
  holds only what lawful sources say; and its first API resources.
- Data limits ([ADR-0010](../../architecture/adr/0010-data-source-strategy-for-the-pilot.md)): no
  formation of any real run (no authorized source). On 2026-11-29 Wikidata, the only usable source
  for rolling stock ([licence register](../../research/LICENSING.md)), states no car lengths and no
  door positions for the Italian fleets, and an overall length only for the ETR 610; manufacturer
  and operator documents wait for the legal opinion of D-0025. The model is therefore developed and
  validated on synthetic data, declared as such, and the catalogue states its gaps.
- Branch: `feat/s03-train-digital-twin`, merged into `main` through one pull request.
- Status: **in progress.**

## Rules for this sprint

- Every geometric quantity is in metres, measured along the train from its front in the direction
  of travel; formulas, sign conventions, assumptions and limits are documented with the code.
- Synthetic vehicles and formations live only in fixtures that state `"nature": "synthetic"`;
  they never enter the reference catalogue or an API response.
- A value whose source RailSpot may not show (authorization neither `not-required` nor `obtained`)
  is withheld from API responses as an explicit unknown.

## Tasks

### S03-C01 — Close the Sprint 2 handoff

- Objective: the approval, the merge of pull request #2 and the commit references on `main`.
- Commit: `docs(ai): record the sprint 2 approval and merge`.

### S03-C02 — Plan the sprint

- Objective: this document.
- Commit: `docs(product): plan sprint 3 train digital twin`.

### S03-C03 — Withhold values RailSpot may not show

- Objective: the API shows a value only when its source's authorization allows it. The station
  catalogue holds RINF identifiers, whose reuse terms are not confirmed; the licence register
  promises that no RINF value is shown to users before that.
- Acceptance: RINF identifiers appear as unknowns with the reason, attributions follow only the
  values shown, and the rule is tested for every resource.
- Commit: `fix(api): withhold values of sources that are not authorized for display`.

### S03-C04 — Geometric model of trains

- Objective: pure value objects for doors, cars and units, a formation of units with their
  orientation and coach numbers, the position of every car and door from the front of the train,
  and the reversal of a formation.
- Acceptance: formulas and conventions documented; invalid geometry rejected at construction.
- Tests: unit tests and Hypothesis properties (contiguous cars, doors within their car, reversal
  as an involution that mirrors positions, coupling as a shift); domain coverage ≥ 90%.
- Commit: `feat(domain): model cars, doors, units and formations`.

### S03-C05 — Rolling-stock contracts, catalogue and synthetic fixture

- Objective: a JSON Schema for the catalogue (sourced overall length, car count and car geometry
  per type), the catalogue of the main types serving the pilot stations, built from one documented
  Wikidata query, and a synthetic formation fixture with a worked example checked by the tests.
- Acceptance: valid against the schemas; every unknown has its reason; the fixture is synthetic.
- Commits: `feat(data): add the rolling-stock schema and catalogue`,
  `test(data): add a synthetic formation fixture with a worked example`.

### S03-C06 — Catalogue in the database

- Objective: migration 0003 for rolling-stock types, the reference importer extended, a repository.
- Acceptance: the migration is reversible and checked against the schema description.
- Commit: `feat(api): store the rolling-stock catalogue`.

### S03-C07 — Rolling-stock resources

- Objective: `GET /api/v1/rolling-stock` and `GET /api/v1/rolling-stock/{type_id}`, sourced as
  every other resource; contract and client regenerated.
- Commit: `feat(api): expose the rolling-stock catalogue`.

### S03-C08 — Sprint 2 follow-ups

- Objective: third-party notices generated with the web build, a refresh procedure for the
  regional timetables, and the design brief updated with the API conventions of ADR-0012.
- Commits: `feat(web): ship the third-party notices of the bundle`,
  `docs(repo): document the timetable refresh`, `docs(design): brief the display of sourced data`.

### S03-C09 — Report and handoff

- Commit: `docs(ai): add the sprint 3 report and handoff`.

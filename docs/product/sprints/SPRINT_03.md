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
- Status: **completed and approved by the Project Owner on 2026-11-29**; merged into `main`
  through pull request [AlexTesta00/railspot#3](https://github.com/AlexTesta00/railspot/pull/3).

## Rules for this sprint

- Every geometric quantity is in metres, measured along the train from its front in the direction
  of travel; formulas, sign conventions, assumptions and limits are documented with the code.
- Synthetic vehicles and formations live only in fixtures that state `"nature": "synthetic"`;
  they never enter the reference catalogue or an API response.
- A value whose source RailSpot may not show (authorization other than `not-required`, `obtained`
  or `not-applicable`) is withheld from API responses as an explicit unknown.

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

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                                       | Outcome                                                                                                                                                                       | Commits                                               |
| ------- | ------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| S03-C01 | Close the Sprint 2 handoff                 | Approval, merge and commit references on `main` recorded                                                                                                                      | `b65e316`                                             |
| S03-C02 | Plan the sprint                            | This plan                                                                                                                                                                     | `bf78124`                                             |
| S03-C03 | Withhold values RailSpot may not show      | Display policy in the use cases: RINF identifiers are unknowns with their reason, attributions follow the values shown, runs of timetables that may not be shown are left out | `649d6fd`                                             |
| S03-C04 | Geometric model of trains                  | Doors, cars, units, formations and reversal, with formulas and conventions (ADR-0013); 30 new domain tests including Hypothesis properties; domain coverage 100%              | `b4484f6`                                             |
| S03-C05 | Contracts, catalogue and synthetic fixture | Two JSON Schemas; seven types from one documented Wikidata request, mostly explicit unknowns; a synthetic worked example checked by the tests                                 | `fe274b6`, `4bde53c`                                  |
| S03-C06 | Catalogue in the database                  | Migration 0003 with sourced-shape checks, the reference importer extended, a repository                                                                                       | `230b73e`                                             |
| S03-C07 | Rolling-stock resources                    | `GET /api/v1/rolling-stock` and `GET /api/v1/rolling-stock/{type_id}`; contract and client regenerated                                                                        | `6843527`                                             |
| S03-C08 | Sprint 2 follow-ups                        | Third-party notices generated by the web build and served as UTF-8; timetable refresh procedure; design brief for sourced data; smoke test of the catalogue                   | `e18c678`, `2e1a86d`, `5692520`, `75184cb`, `922941e` |
| S03-C09 | Report and handoff                         | ADR-0013, decisions D-0033 to D-0037, risk R-19, this report, the handoff and the pull request                                                                                | `b68fc29`                                             |

### Deviations from the plan

- Added: [ADR-0013](../../architecture/adr/0013-geometric-model-of-trains.md), because the
  prediction engine and the clients will depend on the geometric conventions.
- Added: NGINX declares UTF-8 for text responses (`75184cb`), a gap found while testing the
  notices in the container stack, and the smoke test reads the rolling-stock catalogue (`922941e`).
- The display policy also lets through `not-applicable`, RailSpot's own data, as ADR-0012 states;
  the rule of this plan was corrected accordingly.

## What the sources showed

- **Wikidata** (one request, retrieved at 2026-11-29T00:17:05Z) identifies the seven types, but
  states an overall length only for the ETR 610 (187.4 m, without a reference; SBB's fleet page
  gives 187 m) and no car count, car length or door position for any of them; its quantity counts
  the units built, not their cars.
- The catalogue is therefore mostly explicit unknowns. Real geometry needs the legal opinion and
  the requests of D-0025, or measurements on site (risk R-19); until then the model is validated on
  synthetic formations only.

## Problems found and solved during the sprint

| Problem                                                                                                                                               | Resolution                                                                                       |
| ----------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| The Sprint 2 API returned RINF identifiers, although the licence register promises that no RINF value is shown before ERA and RFI confirm their reuse | Display policy (S03-C03, D-0033); no deployment existed, so nothing was published                |
| SQLAlchemy stored Python `None` as JSON `null` in `jsonb` columns, which the sourced-shape checks reject for unknown values                           | `JSONB(none_as_null=True)` for the provenance and geometry columns, caught by the database tests |
| The Vite plugin's imports did not type-check under `nodenext` without file extensions                                                                 | `.ts` extensions, with `allowImportingTsExtensions` in the Node configuration                    |
| NGINX served the notices as `text/plain` without a charset                                                                                            | `charset utf-8`, checked by the smoke test                                                       |
| One local `pnpm check` took more than ten minutes, although its tests ran in 13 s                                                                     | Not reproduced (`uv run` started in 0.02 s afterwards); cause not identified, to be watched      |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 4 — geometric prediction (not started)

The data gate still applies: without the acquisition track of D-0025, Sprint 4 can deliver an
engine validated on synthetic data, and every answer about a real train will state why it cannot
place the coaches.

| ID      | Task                                                                                                                                                                          |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| S04-C01 | Close the Sprint 3 handoff                                                                                                                                                    |
| S04-C02 | Plan the sprint                                                                                                                                                               |
| S04-C03 | Platform axis: a platform as a one-dimensional axis with sourced length, stopping marks and sectors (unknown today, RINF lengths withheld), and synthetic platforms for tests |
| S04-C04 | Geometric engine: place a formation on a platform axis from a stopping reference and the direction of travel, as pure functions with documented formulas and property tests   |
| S04-C05 | Initial uncertainty as bounded intervals and alternative hypotheses (stopping position, unknown orientation), never probabilities without a validated model                   |
| S04-C06 | Mathematical validation: a note with formulas, units, assumptions and limits, and synthetic worked examples checked by the tests                                              |
| S04-C07 | A prediction use case and API resource for a stop of a train run, answering with explicit unknowns and their reasons until formation and platform data exist                  |
| S04-C08 | Report and handoff                                                                                                                                                            |

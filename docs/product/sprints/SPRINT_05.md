# Sprint 5 — Station digital twin

- Start: 2026-11-29, after the Project Owner approved Sprint 4 and decided how OpenStreetMap data
  is used (D-0041).
- Goal: the platforms and walkways of the seven pilot stations from OpenStreetMap, in a separate
  layer: platform edges as one-dimensional axes for the geometric engine, a pedestrian graph with
  stairs, escalators and lifts, the shortest and step-free paths between platforms, and their API
  resources.
- Data ([ADR-0010](../../architecture/adr/0010-data-source-strategy-for-the-pilot.md), D-0041):
  OpenStreetMap (ODbL 1.0) is the source. Its derived data live in tables of their own, are
  offered under ODbL when used publicly and always carry the attribution. Platform assignment,
  formations and stopping positions still have no source, so coach positions stay unknown.
- Branch: `feat/s05-station-digital-twin`, merged into `main` through one pull request.
- Status: **completed and approved by the Project Owner on 2026-11-29**; merged into `main`
  through pull request [AlexTesta00/railspot#5](https://github.com/AlexTesta00/railspot/pull/5).

## Rules for this sprint

- OpenStreetMap data enter only through the documented extract: one Overpass API request per
  station, made by hand and within the service's usage limits, with its retrieval time. The raw
  files are never committed.
- Tables derived from OpenStreetMap are kept apart from RailSpot's own data (prefix `osm_`), and
  every response that shows them carries the ODbL attribution.
- Paths use only mapped public walkways: no way closed to the public and never a crossing of
  tracks at grade (any node shared with a railway track is excluded). They are lengths along the
  ground: no walking time and no advice to hurry (risk R-05).
- Distances are computed on a plane tangent to WGS 84 at each station (error below 5 parts in
  10,000 within 2 km) and cross-checked against PostGIS.
- What the map does not say stays unknown: a platform's sectors, the side of a track that is not
  numbered on the map, a walkway's suitability for wheelchairs.

## Tasks

### S05-C01 — Close the Sprint 4 handoff

- Objective: the approval, the merge of pull request #4 and the commit references on `main`.
- Commit: `docs(ai): record the sprint 4 approval and merge`.

### S05-C02 — Plan the sprint

- Objective: this document and the Project Owner's decision D-0041.
- Commit: `docs(product): plan sprint 5 station digital twin`.

### S05-C03 — Station graph and local geometry

- Objective: a plane tangent to WGS 84 for distances within a station, and a pedestrian graph with
  Dijkstra's shortest and step-free paths, as pure domain code.
- Acceptance: the local distances are checked against geodesic distances; property tests compare
  the paths with an exhaustive search on small graphs.
- Commit: `feat(domain): find shortest and step-free paths in station graphs`.

### S05-C04 — OpenStreetMap layer and importer

- Objective: the extract procedure (query, usage limits, refresh), the parser of Overpass
  documents, migration 0004 for the OpenStreetMap layer, and `railspot-api import-osm`; the
  `openstreetmap` source enabled in the registry.
- Acceptance: the seven pilot stations import; problems are reported with the element at fault;
  the migration is reversible.
- Commits: `feat(stations): derive platform edges and walkways from OpenStreetMap`,
  `feat(api): store and import the OpenStreetMap station layer`.

### S05-C05 — Platform edges

- Objective: one axis per track served by a platform (from platform-edge ways, platform lines or
  the extent of platform areas), its length as mapped, the axis direction by a convention that
  does not depend on how the way was drawn, and the side of the track where the track is numbered
  on the map.
- Acceptance: lengths cross-checked against PostGIS; property tests for the axis convention.

### S05-C06 — Station resources

- Objective: `GET /api/v1/stations/{id}/platforms` and
  `GET /api/v1/stations/{id}/paths?from=&to=&step_free=`, with provenance and the ODbL
  attribution; contract and client regenerated.
- Commit: `feat(api): expose the platforms and paths of the pilot stations`.

### S05-C07 — Report and handoff

- Commit: `docs(ai): add the sprint 5 report and handoff`.

## Changes to the proposal

- The proposal's task "platform edges as the platform input of the coach positions" is deferred:
  without the platform assignment of a run, no edge can be chosen for it.

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                                    | Outcome                                                                                                                             | Commits                         |
| ------- | --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| S05-C01 | Close the Sprint 4 handoff              | Approval, merge and commit references on `main` recorded                                                                            | `d7e0a42`                       |
| S05-C02 | Plan the sprint                         | This plan and decision D-0041                                                                                                       | `99e9642`                       |
| S05-C03 | Station graph and local geometry        | Local plane checked against Vincenty and PostGIS geodesics; Dijkstra compared with an exhaustive search on random graphs            | `88b5ea9`                       |
| S05-C04 | OpenStreetMap layer and importer        | Extracts of the eight pilot stations; adapter with documented derivation rules; migration 0004; `import-osm`; OpenStreetMap enabled | `27f0e38`, `ab8017e`            |
| S05-C05 | Platform edges                          | 152 edges, 134 with the side of the track; axis convention tested in every direction                                                | `27f0e38`                       |
| —       | Brescia, at the Project Owner's request | Eighth pilot station: catalogue entry from OpenStreetMap, coverage entries, extract                                                 | `ef1cdda`                       |
| S05-C06 | Station resources                       | Platforms and walks of the stations; coverage register updated; contract and client regenerated                                     | `118bfea`, `3820f7b`, `628077d` |
| S05-C07 | Report and handoff                      | ADR-0015, decisions D-0042 to D-0045, risk R-20, the extract procedure, this report, the handoff and the pull request               | the closing commits             |

### Deviations from the plan

- Added: Brescia as an eighth pilot station, at the Project Owner's request during the sprint
  (D-0045). Its RINF identifier is an explicit unknown until it is looked up.
- The layout is stored as one document per station rather than as spatial tables (ADR-0015): it
  is always read whole, and spatial indexes wait for a query that needs them.
- Deferred, as the plan stated: platform edges as the platform input of the coach positions,
  which needs the platform assignment of a run.

## What the real data showed

| Station                     | Platform edges (side known) | How the axes were obtained  | Lengths as mapped (m) | Lifts | Pairs of tracks connected (step-free) |
| --------------------------- | --------------------------- | --------------------------- | --------------------- | ----- | ------------------------------------- |
| Riccione                    | 2 (0)                       | 2 platform lines            | 401–409               | 2     | 1 of 1 (1)                            |
| Rimini                      | 10 (8)                      | 6 edges, 4 lines            | 235–559               | 4     | 36 of 36 (36)                         |
| Milano Centrale             | 24 (24)                     | 24 edges                    | 169–443               | 2     | 276 of 276 (276)                      |
| Brescia                     | 16 (16)                     | 15 edges, 1 area            | 121–506               | 18    | 120 of 120 (120)                      |
| Bologna Centrale            | 29 (25)                     | 24 edges, 5 areas           | 163–629               | 11    | 279 of 406 (279)                      |
| Roma Termini                | 34 (32)                     | 13 edges, 19 lines, 2 areas | 84–536                | 3     | 465 of 496 (465)                      |
| Firenze Santa Maria Novella | 12 (5)                      | 12 lines                    | 113–477               | 1     | 66 of 66 (66)                         |
| Napoli Centrale             | 25 (24)                     | 24 edges, 1 line            | 78–510                | 0     | 300 of 300 (276)                      |

- **Lengths as mapped agree with RINF where both exist**, which RailSpot holds for development and
  does not show: Riccione 409 and 401 m against 400 m usable; Milano Centrale 169–443 m against
  156–418 m. At Bologna the mapped 629 m exceeds RINF's 475 m: a mapped length is not a usable one.
- **Curved platforms** needed the side of the track from the nearest segment of the axis: from
  the chord, both tracks of Rimini's island platforms fell on the same side.
- **Tram stops are tagged like train platforms** around Milano Centrale; they are recognised by
  their mode tags and by the absence of a railway track within 25 m.
- **Terminal stations connect every platform at the head**, so every pair of tracks has a walk
  there, step-free too; Bologna's and Roma's missing walks point to gaps in the mapped walkways.
- **The public Overpass server was often at capacity**: most requests were refused with 502 or 504
  before an answer, which the documented procedure handles by retrying with growing pauses.

## Problems found and solved during the sprint

| Problem                                                                  | Resolution                                                                                                                                                            |
| ------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The side of the track from the chord of a curved platform was wrong      | The middle along the axis, and the side from the nearest segment                                                                                                      |
| Tram platforms around Milano Centrale counted as train platforms         | Mode tags, and a railway track within 25 m                                                                                                                            |
| Hypothesis refused positional strategies with a keyword-only flag        | Strategies passed by keyword                                                                                                                                          |
| Local commands sometimes took many minutes although pytest reported 14 s | Diagnosed: the interpreter left at once after the tests, with no thread alive, so the time passed outside the test session in the local environment; CI is unaffected |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 6 — transfer engine (not started)

| ID      | Task                                                                                                                                                 |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| S06-C01 | Close the Sprint 5 handoff                                                                                                                           |
| S06-C02 | Plan the sprint                                                                                                                                      |
| S06-C03 | Connections at a station from the imported timetables: the runs that a passenger can change to, with scheduled times and their provenance            |
| S06-C04 | Walking times as ranges from documented walking speeds (a sourced assumption, with step-free speeds), never a single promise                         |
| S06-C05 | Margins of a connection as intervals, with the platform of each run unknown until a source gives it, and explicit states such as "platforms unknown" |
| S06-C06 | The acceptance scenario AS-001 (Riccione to Milano Centrale, then towards Brescia) worked through with what is known and what is missing             |
| S06-C07 | A connection resource for a run at a station                                                                                                         |
| S06-C08 | Report and handoff                                                                                                                                   |

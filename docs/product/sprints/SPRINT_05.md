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
- Status: **in progress.**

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

# ADR-0015: Station layer from OpenStreetMap

- Status: Accepted (the separate layer was decided by the Project Owner, D-0041; the technical
  choices below are reversible and documented by the coding agent)
- Date: 2026-11-29

## Context

Sprint 5 builds the station digital twin of the pilot stations: where each platform runs, on
which side of its track, and how passengers walk between platforms. On 2026-11-29 OpenStreetMap
(ODbL 1.0) is the only source RailSpot may show for this; RINF is held for development only and
RFI's ePIR needs an account. The constraints are:

- OpenStreetMap-derived data stay in a separate layer, offered under ODbL when used publicly
  (D-0041), and are attributed wherever they are shown;
- the public Overpass API is meant for moderate, human-operated use;
- the domain stays pure and testable without a database ([`AGENTS.md`](../../../AGENTS.md) §4);
- guidance never suggests unsafe routes (§5, risk R-05).

## Decision

- **Manual extract.** One Overpass request per station, made by hand and documented in
  [`CONTRIBUTING.md`](../../../CONTRIBUTING.md) §7, imported with `railspot-api import-osm` and its
  retrieval time. Extracts are never committed.
- **One document per station.** The derived layout is stored as one versioned `jsonb` document in
  `osm_station_layouts`, a table that holds OpenStreetMap-derived data only. It is always read
  whole; spatial indexes wait for a query that needs them.
- **Derivation rules** (documented with the adapter, the "method" of ODbL §4.6): platforms are
  `railway=platform` ways and multipolygons, or `public_transport=platform` with `train=yes`,
  within 25 m of a `railway=rail` track; tram, metro and bus platforms are left out. A track's
  axis comes from its mapped platform edge, else from the platform's line, else from the two
  farthest vertices of its area.
- **Axis convention.** The axis starts at the end from which its chord heads into the eastern half
  of the compass, so it does not depend on the direction in which a way was drawn. Lengths are
  measured on a plane tangent to WGS 84 at the station (error below 5·10⁻⁴ within 2 km, checked
  against PostGIS).
- **Side of the track.** Known only where the map numbers the track (`railway:track_ref`) within
  20 m of the middle of the axis, and taken from the nearest segment of the axis, so that it
  holds for curved platforms; otherwise an explicit unknown.
- **Walkways.** Footways, pedestrian ways, stairs, corridors, platforms and the outer ways of
  platform multipolygons, unless closed to the public; escalators follow `conveying`; lifts are
  `highway=elevator` nodes. **Tracks are never crossed on foot**: every node shared with a railway
  track, or tagged as a crossing, is removed.
- **Paths.** Dijkstra's shortest walk between any point of two platforms, optionally step-free;
  lengths along the ground, with stairs, escalators and lifts counted, and no walking time.
  Values are `inferred` from `openstreetmap`, `unverified`, and noted as not checked on site.

## Consequences

- The station resources answer for every pilot station whose extract has been imported; a station
  without one gets an explicit unknown.
- A path starts anywhere on a platform; the coach position as a starting point comes with the
  transfer engine.
- Mapping errors (a missing connection, a walkway not tagged as private, an untagged crossing
  without a shared node) pass into the paths; they are as reliable as the map (risk R-20).
- Platform lengths are those mapped, not RINF's usable lengths; sectors and stopping marks remain
  without a source.

## Alternatives considered

- **Geofabrik regional extracts** (about 2.1 GB for Italy) and a PBF reader: lawful, but heavy for
  eight stations and a new dependency.
- **Relational tables of nodes and arcs with PostGIS geometry**: better for spatial queries, more
  schema for data that is always read whole today.
- **Routing in the database (pgRouting)**: not in the pinned PostGIS image, and the graph is small.
- **Crossing tracks where the map allows it**: rejected for safety; passengers are only ever
  routed over mapped bridges, underpasses and the heads of terminal platforms.

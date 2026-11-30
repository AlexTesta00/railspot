# ADR-0025: Plausible walks between platforms

- Status: Accepted (the bound is the Project Owner's decision D-0084; how an implausible walk is
  answered is adopted by the coding agent, to be reviewed in the architectural supervision)
- Date: 2026-11-30

## Context

RailSpot answers the shortest walk between two platforms along the OpenStreetMap walkways
(ADR-0015), tells it step by step (ADR-0024) and bounds the walk of a connection over every pair of
platforms of the station. Where the map misses a connection, the shortest walk may not exist
(Bologna Centrale) or may exist and be absurd: 3578 m between the platforms of tracks 13 and 25 of
Napoli Centrale, which lie 177 m apart, along seven platforms end to end. Told step by step, such a
walk reads as instructions a passenger would follow, and one absurd pair stretches the walking bound
of every connection at its station.

Every walk between two platforms of the eight pilot stations, shortest and step-free (2934 walks),
was measured against two straight distances: between the nearest mapped points of the two
platforms, and between the two ends of the walk (Sprint 14 report).

## Decision

- **Distance between platforms.** The straight distance between the nearest nodes of the two
  platforms, the points of the map that outline them or join them to walkways, in the local plane.
- **Bound (D-0084).** A walk of length `L` between platforms `d` apart is plausible when
  `L <= 3 d + 400 m`; the factor admits the detours of a station, the allowance a walk along a
  platform to its stairs, underpass or head.
- **Withheld, never corrected (D-0085).** An implausible walk is answered as unknown, with its
  length, the distance and the limit, and no step of it is shown. Connections leave its pair out of
  the walking bound and count it apart from the pairs the map does not connect; a connection that
  would fit then depends on the platforms.
- **One rule for every walk.** Shortest and step-free walks are checked alike, at every station;
  the check says nothing about walking time.
- **Gaps listed for the map's contributors (D-0086).** `railspot-api map-gaps` lists, for each
  station asked, the platforms that no walkway reaches, the groups of platforms the walkways join
  both ways and the pairs of tracks without a walk or with an implausible one, shortest and
  step-free, with links to the map elements of the platforms involved and the OpenStreetMap
  attribution. RailSpot does not edit the map.

## Consequences

- On the pilot stations the bound withholds 239 of the 300 shortest walks of Napoli Centrale and 81
  of the 453 step-free walks of Roma Termini, and no walk of the six other stations nor any shortest
  walk at Roma Termini. Among the step-free walks withheld at Roma Termini, some long walks to the
  remote platforms (1 Est, 2 Est, 25 to 29) may be real.
- A passenger is never led along a walk the map makes absurd: the answer says that the map is likely
  wrong, with its figures.
- The gaps of the map behind withheld and missing walks are listed for each pilot station, to be
  fixed in OpenStreetMap by its contributors; a re-import after a fix brings the walks back.
- The bound is a check of the map, not a validated model: a wrong walk can stay within it.

## Alternatives considered

- **The distance between the ends of the walk** (`L <= 3 d + 200 m`): it keeps the remote walks of
  Roma Termini, but a walk along a whole platform and back moves its own ends apart, so zig-zags of
  up to 1.5 km between platforms 25 to 50 m apart at Napoli Centrale pass it.
- **A stricter bound** (`L <= 2 d + 200 m`): it also withholds walks that look real at Firenze
  S.M.N., Bologna Centrale and Roma Termini, up to 500 m along a platform.
- **A ratio alone** (`L <= k d`): it withholds short real walks between neighbouring platforms,
  three or four times their distance through stairs and an underpass.
- **Correcting the map in RailSpot**: adding a connection the map lacks would invent station data;
  fixes belong to OpenStreetMap.

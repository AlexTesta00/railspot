# ADR-0024: The steps of a walk

- Status: Accepted (scope approved by the Project Owner, D-0080; the rules are adopted by the coding
  agent, to be reviewed in the architectural supervision)
- Date: 2026-11-30

## Context

RailSpot computes the shortest walk between two platforms over the OpenStreetMap walkway graph
(ADR-0015) and answered with its length and its counts of stairs, escalators and lifts. The
approved screen (D-0077) shows the walk as numbered steps. In the eight pilot extracts most stairs
carry an `incline` and underpasses a `tunnel` tag, while levels are mapped in three stations only.

## Decision

- **What each stretch keeps.** The import keeps, per arc, whether it goes up or down (`incline`:
  `up`, `down` or a signed slope, reversed for travel against the way) and whether it is an
  underpass (`tunnel=yes`) or an overpass (a `bridge` other than `no`). The stored layout becomes
  version 2; version 1 still reads, with neither known.
- **Steps.** Consecutive arcs travelled the same way form a step: a walk (same passage, along the
  platform of the same tracks or of none), stairs or an escalator (consecutive flights are one
  step, with a direction only when every flight the map describes agrees), or a lift taken.
- **Lifts.** A lift is taken where the walk changes walkway at a lift node; one passed along the
  same walkway is not, nor one at either end when the walk goes on along the platform. The count of
  lifts of a walk is the count of lifts taken.
- **Links.** A walk shorter than 10 m between other steps (a platform's link to its stairs, a
  landing) joins a neighbouring walk, or else the next step; the lengths still add up to the walk.
- **Honesty.** A step says what the map says: no walking time, no level, no landmark, no "safe".
  The walk begins at the point of the platform nearest to its next step, which the interface says.

## Consequences

- Through stations read as "down the stairs, through the underpass, up the stairs"; where the map
  gives no incline, the stairs have no direction.
- The pilot stations are re-imported from their extracts to gain the new fields; layouts stored
  before keep working without them.
- Levels, landmarks and platform sectors would make the steps richer; they wait for the map or for
  another source.

## Alternatives considered

- **Levels from the `level` tag**: precise where mapped, missing in five pilot stations.
- **Every arc as a step**: complete, but full of links of a few metres.
- **Instructions written by the API**: the API returns structured steps and the interface words
  them in Italian, as for every other answer (D-0055).

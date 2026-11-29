# ADR-0013: Geometric model of trains

- Status: Accepted (reversible; adopted by the coding agent and documented, to be reviewed in the
  architectural supervision of the prediction engine)
- Date: 2026-11-29

## Context

The prediction engine of Sprint 4 answers where each car and door of a train will be along a
platform. It needs a geometric model of the train that is independent of the platform and of where
the train stops. The coordinate conventions are hard to change once the engine, the API and the
clients depend on them.

The constraints are:

- units are SI and models document formula, units, sign conventions, assumptions and limits
  ([`AGENTS.md`](../../../AGENTS.md) §4);
- the domain is pure Python with immutable data;
- every railway value keeps its provenance ([ADR-0009](0009-data-contracts-and-reference-data.md));
- on 2026-11-29 no source RailSpot may use states car lengths, door positions or the cars of the
  Italian fleets: Wikidata gives an overall length for one of seven types (ETR 610), and the
  documents of manufacturers and operators wait for the legal opinion of D-0025.

## Decision

- **One dimension, in metres.** The model is longitudinal: cars are intervals, doors are centre
  lines with a width and the sides they open on. Curvature, platform gaps and coupler play are
  ignored.
- **Vehicle coordinates.** A car or unit has two ends, A and B. Positions inside a car are measured
  from its end A towards its end B; sides are named as seen from end A facing end B. Car lengths
  are lengths over couplers or buffers, so a unit's cars, end to end, make up its whole length.
- **Train coordinate.** `x` is the distance in metres from the front of the train towards its
  rear, along the direction of travel: `0` at the leading end, `L` (the formation length) at the
  rear end. Sides are relative to the direction of travel.
- **Formations.** A formation is an ordered list of units, each with an orientation (`a-first` or
  `b-first`) and one coach number, or none, per car in the unit's own order.
- **Formulas.** Car `k` in running order spans `[s_k, s_k + l_k]` with `s_k = l_1 + … + l_(k-1)`.
  A door at offset `a` from end A is centred at `s_k + a` when the car leads with end A, and at
  `s_k + l_k − a` when it leads with end B, where left and right swap. A reversal maps every `x`
  to `L − x` and swaps every side; applied twice it returns the original formation. Coupling two
  formations shifts the positions of the second by the length of the first. Sums use `math.fsum`.
- **Validation at construction.** Positive lengths; at most 40 m per car and 3 m per door; doors
  ordered, inside their car and not overlapping on the same side; a type's car lengths add up to
  its stated length within 0.1 m.
- **Sourced as a whole.** A type's car geometry is one sourced value: sources describe the layout
  of a type, not each car separately.
- **No uncertainty in the model.** Positions are exact sums of the given lengths. Manufacturing
  tolerances, coupler play and the stopping position belong to the prediction engine, which will
  map train coordinates onto a platform axis.
- **Synthetic validation.** Until a lawful source exists, the model is validated on synthetic
  formations declared `"nature": "synthetic"`, worked out by hand and checked by the tests; they
  never enter the catalogue or an API response.

## Consequences

- The prediction engine receives car and door intervals in train coordinates and applies the
  stopping position and the direction of travel to place them on a platform.
- Geometry from a future source must be converted into this convention (offsets from end A, door
  centre lines), and the conversion documented with the source.
- Clients receive sides relative to the direction of travel; the platform side needs the platform
  geometry of Sprint 5.
- Per-vehicle variations within a type (refurbishments, door changes) are not represented; they
  would become separate types or uncertainty.

## Alternatives considered

- **Positions measured from the rear, or from a platform reference**: the formation does not
  depend on where it stops; placing it on a platform is a separate transformation.
- **Door positions per unit instead of per car**: coach numbers name cars, and per-car geometry
  lets each car be validated on its own.
- **Integer millimetres**: exact, but against the SI rule of the code and the data contracts;
  floats in metres with `fsum` are exact far below a millimetre for trains of a few hundred metres.
- **Two or three dimensions** (curvature, platform edge offsets): not needed for door-level
  guidance at the precision sources provide; to be reconsidered with the platform geometry of
  Sprint 5.

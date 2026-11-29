# ADR-0014: Placement along a platform and its uncertainty

- Status: Accepted (reversible; adopted by the coding agent and documented, to be reviewed in the
  architectural supervision of the prediction engine)
- Date: 2026-11-29

## Context

RailSpot's first prediction tells a passenger where each coach and door of a train will be along
a platform. [ADR-0013](0013-geometric-model-of-trains.md) gives the position of every car and door
along the train; placing them on a platform needs where the train stops and which way it travels,
and both are uncertain.

The constraints are:

- no reliability percentage or prediction interval may be shown unless it was built and validated
  for that purpose, and no LLM replaces geometric computation ([`AGENTS.md`](../../../AGENTS.md)
  §5);
- models document formula, units, sign conventions, assumptions, limits and references, prefer
  pure functions and immutable data, and have property tests for their invariants (§4, §6);
- on 2026-11-29 no source RailSpot may use publishes formations of real runs, platform
  assignments, platform geometry or stopping positions (risks R-01, R-17 and R-19).

## Decision

- **Platform axis.** Positions `p` are in metres along a platform edge, from its start (`p = 0`)
  to its end (`p = L`, the usable length); the source of the platform states which end is the
  start. Sectors are labelled, non-overlapping intervals of the axis.
- **Stopping position.** An interval `F = [f1, f2]` of positions where the front of the train may
  come to rest, and the direction of travel `d` (`+1` towards increasing `p`, `-1` towards
  decreasing `p`). `F` is a sourced input: the engine adds no tolerance of its own.
- **Mapping.** The point `x` metres behind the front of the train is at `p = f - d·x`. A stretch of
  the train, a car or a door, sweeps over `F` an interval of possible positions (its union over
  `F`) and keeps an interval of certain positions (its intersection over `F`), which is empty when
  `F` is wider than the stretch. The formulas and their derivation are in the
  [validation note](../GEOMETRIC_ENGINE.md).
- **Platform relation.** Each car and door is `within` the platform, `partly` beyond an end, or
  `beyond` both, judged on its possible positions; cars report the sectors they may occupy and
  doors the sectors their centre line may be in.
- **Alternatives, not weights.** What is not known and discrete (the direction of arrival, a
  unit's orientation, an alternative formation) is enumerated as hypotheses, each placed on its
  own. A coach's possible positions are their union over the hypotheses and its certain positions
  their intersection over all of them; the answer names the hypotheses that contain the coach. No
  probability is attached to any hypothesis or position.
- **Provenance of the result.** Computed positions are `inferred` values whose source is the
  registry entry `railspot-geometric-engine`, obtained at the instant of computation and valid
  while every input is valid; the note names the sources of the inputs. When an input is missing,
  the result is an unknown that gives every missing input's reason.
- **Scope left out.** Stopping marks (no source says where they are or which trains they apply
  to) and the side of the track the platform lies on (station model): doors keep their sides
  relative to the direction of travel.

## Consequences

- Clients must show ranges and alternatives, distinguishing where a coach may be from where it
  certainly is, and must not reduce them to a single point.
- An adapter builds `F` from the range its source states, for example the uncertainty of the
  provenance; a stopping position whose source states no uncertainty is not used as an exact stop.
- Every hypothesis multiplies the work and the answer; the first adapter that enumerates them
  must bound their number.
- Accuracy against real stops is unknown until real data exist; no figure about it is published.
- A statistical model (Sprint 9) may later weight hypotheses or narrow `F`, but only once it has
  been built and validated, through a new decision.

## Alternatives considered

- **A probabilistic model** (for example a normal stopping error, or Monte Carlo sampling):
  needs distributions that nobody has measured; forbidden without validation.
- **A single best-estimate position**: hides the uncertainty the passenger needs to see.
- **A default tolerance** (for example ±5 m): an invented figure.
- **An interval-arithmetic or numerical library**: one-dimensional sums and differences need none;
  pure Python keeps the engine dependency-free and its rounding explicit.
- **Enumerating orientations inside the engine**: which alternatives exist depends on what each
  source leaves open, so the caller enumerates them.

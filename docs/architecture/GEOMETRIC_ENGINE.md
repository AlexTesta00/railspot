# Geometric engine: formulas and validation

This note documents and validates the placement of a train along a platform
([ADR-0014](adr/0014-placement-along-a-platform.md)), built on the geometric model of trains
([ADR-0013](adr/0013-geometric-model-of-trains.md)). The code is
`apps/api/src/railspot_api/domain/placement.py`, with `intervals.py` and `platform.py` beside it.

## Quantities and units

| Symbol         | Meaning                                                                   | Unit |
| -------------- | ------------------------------------------------------------------------- | ---- |
| `x`            | Distance from the front of the train towards its rear (ADR-0013)          | m    |
| `p`            | Position along the platform edge, from its start (`0`) to its end (`L`)   | m    |
| `L`            | Usable length of the platform edge                                        | m    |
| `F = [f1, f2]` | Positions where the front of the train may come to rest, `f1 ≤ f2`        | m    |
| `d`            | Direction of travel: `+1` towards increasing `p`, `-1` towards decreasing | —    |
| `[a, b]`       | A stretch of the train: a car, or a door `[c - w/2, c + w/2]`, `a ≤ b`    | m    |
| `c`, `w`       | Centre line and clear width of a door                                     | m    |

Sides of doors are relative to the direction of travel, as in ADR-0013.

## Formulas

**Mapping.** With the front at `f`, the train extends behind it, against the direction of travel,
so the point `x` is at

```text
p(x) = f − d·x
```

**A stretch at one stop.** The stretch `[a, b]` occupies `[f − b, f − a]` when `d = +1` and
`[f + a, f + b]` when `d = −1`. Both are `[f + u, f + v]` with

```text
[u, v] = [−b, −a]  if d = +1,      [u, v] = [a, b]  if d = −1,      v − u = b − a ≥ 0.
```

**Over the stopping range.** As `f` runs over `F`, the interval `[f + u, f + v]` slides without
changing its width, so

```text
possible = ⋃ over f in F of [f + u, f + v] = [f1 + u, f2 + v]       width (b − a) + (f2 − f1)
certain  = ⋂ over f in F of [f + u, f + v] = [f2 + u, f1 + v]       width (b − a) − (f2 − f1)
```

The union has no gap because consecutive positions of the sliding interval overlap; the
intersection is empty when `f2 − f1 > b − a`, that is when the stopping range is wider than the
stretch. In the terms of mathematical morphology the possible positions are the dilation of the
stretch by `F`, and the certain positions its erosion.

**Door centres.** The centre line `c` lies in `[f1 − d·c, f2 − d·c]`.

**Platform relation.** A car or door is `within` the platform when its possible positions lie in
`[0, L]`, `beyond` when they share no stretch of positive length with it, and `partly` otherwise.
Because `F` is an interval, `within` holds for every stop in the range and `beyond` for none.

**Sectors.** A car lists the sectors its possible positions share a stretch of positive length
with; a door lists those of its centre line, and a single position on the boundary of two sectors
is in both.

**Hypotheses.** For hypotheses `H1 … Hn` (each a formation with a stopping position), a coach has

```text
possible(coach) = ⋃ possible_i(coach)     over the hypotheses that contain it, merged
certain(coach)  = ⋂ certain_i(coach)      over all hypotheses; empty if one lacks the coach
```

## Assumptions

- The train is rigid and the platform edge straight: one dimension, as in ADR-0013.
- Car and door positions along the train are exact (ADR-0013); `F` is the only uncertainty, and
  it is stated by the source of the stopping position. No tolerance is added.
- The front of the train comes to rest within `F`; the direction of travel is known within each
  hypothesis.
- The source of the platform states which end is the start of the axis, and its sectors.

## Limits

- No probability: the engine says where a coach may be and where it certainly is, not how likely
  any position is.
- No platform side: which doors open onto the platform needs the station model.
- No stopping marks: the stopping range is an input, not derived from marks.
- No motion: positions are those at rest.
- Rounding: sums and differences of a few hundred metres are exact to about `10⁻¹³` m. When the
  stopping range is exactly as wide as a stretch, the certain positions shrink to a single position,
  which rounding may turn into none; the property tests accept either.
- Accuracy against real stops is unknown: no real formation, platform or stopping position is
  available (risks R-01, R-17, R-19).

## Validation

### Worked example

The synthetic fixture
[`data/fixtures/placements/synthetic-short-platform.json`](../../data/fixtures/placements/synthetic-short-platform.json)
places the synthetic 90 m formation of
[`synthetic-two-units.json`](../../data/fixtures/formations/synthetic-two-units.json) (coaches 1,
2, 4 and 3 from the front, spanning `[0, 20]`, `[20, 45]`, `[45, 70]` and `[70, 90]`) along an
invented 85 m platform with sectors A `[0, 20]`, B `[20, 45]`, C `[45, 65]` and D `[65, 85]`.

For coach 2 arriving towards increasing positions with `F = [84, 88]`: `a = 20`, `b = 45`, `d = +1`,
so `[u, v] = [−45, −20]`; the possible positions are `[84 − 45, 88 − 20] = [39, 68]` and the certain
ones `[88 − 45, 84 − 20] = [43, 64]`, within the platform and over sectors B, C and D.

| Coach | Towards increasing, `F = [84, 88]`: possible / certain | Towards decreasing, `F = [1, 5]`: possible / certain | Over both: possible / certain    |
| ----- | ------------------------------------------------------ | ---------------------------------------------------- | -------------------------------- |
| 1     | `[64, 88]` / `[68, 84]`, partly beyond the end         | `[1, 25]` / `[5, 21]`                                | `[1, 25]` and `[64, 88]` / none  |
| 2     | `[39, 68]` / `[43, 64]`                                | `[21, 50]` / `[25, 46]`                              | `[21, 68]` / `[43, 46]`          |
| 4     | `[14, 43]` / `[18, 39]`                                | `[46, 75]` / `[50, 71]`                              | `[14, 43]` and `[46, 75]` / none |
| 3     | `[−6, 18]` / `[−2, 14]`, partly beyond the start       | `[71, 95]` / `[75, 91]`, partly beyond the end       | `[−6, 18]` and `[71, 95]` / none |

Coach 2 is the only one whose place is certain whichever way the train arrives. The rear door of
coach 3 is beyond the end of the platform when the train arrives towards decreasing positions.
Every car, door and coach of the fixture is checked by
`apps/api/tests/domain/test_placement_fixture.py`.

### Properties

`apps/api/tests/domain/test_placement.py` checks with Hypothesis, on random formations and stopping
ranges:

- an exact stop places the cars end to end behind the front, each as long as the car;
- the possible positions widen and the certain ones narrow by the width of the stopping range;
- for every stop in the range, the car lies within its possible positions and covers its certain
  ones, and each door centre lies within its range;
- moving the stopping range moves every position by the same amount;
- the opposite direction of travel mirrors every position about the stopping range;
- the reversal of ADR-0013, travelling the other way from the other end, occupies the same places
  with the doors on the same physical side;
- a wider stopping range never adds certainty;
- doors share the reach of a car that is wholly on or off the platform;
- the coach summaries contain every hypothesis's possible positions and are contained in each
  hypothesis's certain positions.

## References

- [ADR-0013](adr/0013-geometric-model-of-trains.md) and
  [ADR-0014](adr/0014-placement-along-a-platform.md).
- R. E. Moore, _Interval Analysis_, Prentice-Hall, 1966: arithmetic on closed intervals.
- J. Serra, _Image Analysis and Mathematical Morphology_, Academic Press, 1982: dilation and
  erosion, of which the possible and certain positions are one-dimensional cases.

# ADR-0016: Connections and the walking-speed assumption

- Status: Accepted (reversible; adopted by the coding agent and documented, to be reviewed in the
  architectural supervision of the transfer engine)
- Date: 2026-11-29

## Context

A passenger changing trains needs to know whether the connection fits. RailSpot has scheduled
times (Trenord), the walkways of the pilot stations (OpenStreetMap) and no platform assignment,
stopping position or real-time data. The rules forbid guaranteeing a connection, showing
reliability figures that were not validated, and inventing values ([`AGENTS.md`](../../../AGENTS.md)
§5).

## Decision

- **Scheduled window.** A connection is a departure from the stop where the arriving run calls,
  within a window after its scheduled arrival, on the same service date.
- **Walk as an interval.** While the platforms and the positions along them are unknown, the walk
  spans every pair of platforms of the station: from their nearest points (the shortest walk) to a
  conservative upper bound that adds both platform lengths, or one length along a single platform.
  Known platforms narrow it to their pair.
- **Walking speeds.** 3 to 4 feet per second (0.9144 to 1.2192 m/s), the design speeds of the
  U.S. Manual on Uniform Traffic Control Devices, 2009 edition, Section 4E.06, read from the FHWA
  site on 2026-11-29. It is a documented assumption for walking on the level, carried with its
  provenance (registry entry `fhwa-mutcd`), not a measurement and not validated for Italian
  stations.
- **Margin and state.** Walking time `[d1 / v2, d2 / v1]`; margin `window − time`; state `fits`,
  `depends` or `too-short`. A connection with pairs of platforms the map does not connect cannot
  `fit`. No probability, and no state is a guarantee.
- **Notice.** Every answer says that it is on schedule, that delays are unknown, and that time on
  stairs, escalators and lifts is not included.

## Consequences

- Without platforms, most short connections "depend": the answer is honest and shows what data
  would decide it (platforms, then coach positions).
- A source of platforms or of real-time data changes the inputs, not the model.
- Walking speeds and the omission of vertical movement must be validated with observations before
  they support any promise (risk R-21).

## Alternatives considered

- **A single typical speed** (for example 1.34 m/s from the pedestrian literature): it hides the
  spread of walkers, and the value was not read in its primary source.
- **The shortest walk only**: it would make every connection look easier than it can be.
- **Probabilities from an assumed distribution of speeds**: no distribution has been measured.

# ADR-0012: API conventions for railway data

- Status: Accepted (reversible; adopted by the coding agent and documented)
- Date: 2026-11-29

## Context

Sprint 2 adds the first `/api/v1` resources: station search and detail, the coverage register and
train runs. Clients (the web application, later mobile apps and partners) need one way to read
provenance, unknowns, licence obligations and errors, and the conventions are hard to change once
partners depend on them.

## Decision

- **Sourced values keep the shape of the data contracts**: `{value, provenance}` for a known value,
  `{value: null, unknown_reason}` for an unknown one (ADR-0009). Nothing is omitted silently: a
  missing value is always explained.
- **Platforms and formations are explicit unknowns** until an authorized source exists (ADR-0010):
  every call of a train run carries `platform: {value: null, unknown_reason: …}`.
- **Attributions travel with the data**: every response that contains third-party values lists
  the attribution texts their licences require, taken from the source registry.
- **Only displayable sources are shown**: a value whose source has an authorization other than
  `not-required`, `obtained` or `not-applicable` (RailSpot's own data) is replaced by an unknown
  that names the source, and runs of such timetables are left out. RailSpot can keep data for
  development that it may not show (for example RINF identifiers, ADR-0010).
- **Coverage is reported, not implied**: a train-run lookup returns the timetables it consulted and
  whether each covers the requested date, so an empty list distinguishes "no such run" from "not
  covered".
- **A train number is not an identifier**: lookups take a public number and a service date and
  return a list, because one number can name several runs on one date.
- **Time**: instants are UTC (RFC 3339 with `Z`); service dates are calendar dates in the
  operator's time zone.
- **Errors are RFC 9457 problem details** (`application/problem+json`): 404 for unknown resources,
  422 for queries that cannot be answered as asked, 503 with `Retry-After` when the database is
  missing or unreachable. FastAPI's own validation errors (422) keep their standard format.
- **Bounded queries**: every list has a maximum size and every search a maximum extent.

## Consequences

- Clients must render unknowns and attributions; the design brief for Claude Design will include
  them ([`DESIGN_HANDOFF.md`](../../design/DESIGN_HANDOFF.md) to be updated before Sprint 8).
- Within `/api/v1` these conventions only grow backwards-compatibly; a change of shape needs a new
  version.

## Alternatives considered

- **Flattening values and dropping provenance from responses**: smaller payloads, but it would hide
  the age, status and source the brief requires to show.
- **Returning `null` without a reason**: indistinguishable from "zero" or "not applicable" for a
  client; rejected.
- **A custom error format**: RFC 9457 is standard and supported by client libraries.

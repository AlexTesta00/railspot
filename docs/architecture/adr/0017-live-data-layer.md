# ADR-0017: Live-data layer, built and validated on synthetic feeds

- Status: Accepted (reversible; adopted by the coding agent and documented, to be reviewed in the
  architectural supervision of the live-data layer)
- Date: 2026-11-30

## Context

The roadmap's Sprint 7 was to bring live data. No live source is authorized (D-0024, D-0025): the
only official live feed of a pilot operator is Trenord's GTFS-Realtime through E015
(`trenord-e015`), offered after an adhesion contract whose terms on derived information are unclear,
and RFI's dynamic data are not yet on the National Access Point. The Project Owner chose to build
the layer on synthetic feeds (D-0049), so that a source can be connected once it is authorized. The
[provider contract](../PROVIDER_CONTRACT.md) fixed in Sprint 1 the rules every adapter follows.

## Decision

- **Live updates in the domain** (`domain/live.py`). A live update of a run states expected times
  for some calls (a delay or an instant), skipped calls, calls without data, or a cancellation.
  Delays propagate to the later events of the run as GTFS-Realtime defines; where its trip-updates
  page and its reference disagree on calls without data, RailSpot follows the reference's worked
  example: those calls and the later ones are unknown until the next stated delay. An update that
  names calls wrongly or out of order, or makes the expected times go backwards, is refused whole.
  Live data are fresh within the period the source's data stay current, stale until the period
  RailSpot may keep them, and expired after it.
- **GTFS-Realtime first.** It is the format of `trenord-e015` and the companion of the GTFS
  timetables RailSpot imports. A small Protocol Buffers wire reader decodes the fields RailSpot
  uses, typed end to end and with bounded work. A feed that breaks the format or RailSpot's
  expectations (unsupported version, differential update, no creation time, a creation time in the
  future) is rejected whole with a typed failure; a trip update with implausible values is refused
  alone and counted; added, duplicated, new and unscheduled trips, and updates without a trip id or
  a start date, are counted as unused. A deleted trip is read as cancelled.
- **Polling under the provider contract.** One poller per configured feed reads it at its interval
  and keeps only its last valid feed, in memory, until the keeping period ends. Before every read
  the source registry must enable the source. Requests go over HTTPS to the feed's host only,
  follow at most three redirects on that host, have connection, read and overall time limits,
  refuse compressed and oversized bodies, ignore the environment's proxies and identify RailSpot
  with a generic user agent. Failures back off exponentially with jitter, honour `Retry-After`,
  and open a circuit after five failures in a row or a refusal of access; with one poller per
  source, the poller's schedule is the retry policy of the contract.
- **Configuration.** `RAILSPOT_LIVE_FEEDS`, a JSON list, empty by default: source and timetable,
  format, URL, refresh interval (10 s to 1 h), and how long the data stay current and may be kept.
  Credentials are not supported yet: each source's scheme is built with its adapter.
- **Using live data.** A run keeps its scheduled calls and gains a live state: the expected times
  with their provenance (status `observed`, `observed_at` the source's measurement, `valid_until`
  the end of the current period) and freshness, or the reason there are none. A run without an
  update has no live information and is never presented as on time. Connections measure each window
  between the times used, fresh expected times where they exist and scheduled times elsewhere, and
  say which each side uses; a departure the live data cancel or skip is listed without an
  assessment, and a connection a delay breaks stays in the answer as too short. Stale data are shown
  with their age and never used. `GET /api/v1/live-feeds` reports each configured feed.
- **Synthetic feeds only in the tests.** No setting of a running API can serve them.

## Consequences

- Connecting an authorized source takes its written authorization, its registry entry enabled,
  its feed configured with the timing its terms allow and, if it needs one, its authentication
  scheme; the timetable whose trip ids it uses must be imported.
- With no source enabled every real answer stays on schedule and says why.
- Each API process polls on its own: several processes multiply the load on a source.
- Expected times are the operator's estimates as published; RailSpot does not validate them
  (risk R-22). Platforms from live data are not read yet: no candidate source publishes them in
  GTFS-Realtime.

## Alternatives considered

- **The official Protocol Buffers runtime with generated bindings**: untyped generated code under
  mypy strict and two more dependencies, one with a native extension, for a dozen fields; to
  revisit if RailSpot needs more of the format (vehicle positions, alerts).
- **Fetching at request time**: request latency and source load would follow traffic; polling
  bounds both.
- **A shared cache service**: a new component for one process; reconsidered with horizontal
  scaling.
- **Using stale data in assessments**: old delays would be presented as current.
- **Hiding deleted trips, as GTFS-Realtime asks**: a passenger who looks the run up would not learn
  that it will not run.

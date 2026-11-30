# Sprint 7 — Live-data foundations

- Start: 2026-11-30, after the Project Owner approved Sprint 6 and chose option A of its report
  (D-0049).
- Goal: the layer that will carry live data once a source is authorized, validated on synthetic
  feeds: live updates of train runs (expected times, skipped stops, cancellations) with the
  propagation rules of GTFS-Realtime; freshness states; a decoder of GTFS-Realtime trip updates; a
  poller that applies the [provider contract](../../architecture/PROVIDER_CONTRACT.md); the last
  valid feed kept with its age; train runs and connections that use fresh live data and otherwise
  fall back to the schedule, saying why.
- Data limits ([ADR-0010](../../architecture/adr/0010-data-source-strategy-for-the-pilot.md),
  D-0024): no live source is authorized. The only official live feed of a pilot operator is
  Trenord's GTFS-Realtime through E015 (`trenord-e015`), offered after an adhesion contract whose
  terms on derived information are unclear; RFI's dynamic data are not yet on the National Access
  Point. No feed is configured, so every real answer stays on schedule and says so.
- Format: GTFS-Realtime trip updates, the open standard of `trenord-e015` and the companion of the
  GTFS timetables RailSpot imports. Field numbers and rules were read on 2026-11-30 from the
  published `gtfs-realtime.proto` and the gtfs.org reference.
- Branch: `feat/s07-live-data-foundations`, merged into `main` through one pull request.
- Status: **in progress.**

## Rules for this sprint

- Synthetic feeds are declared as such and exist only in the tests: no setting of a running API
  can serve them, and nothing synthetic reaches a response outside the tests.
- No live source is enabled. A feed can be configured, but it is fetched only while its registry
  entry is enabled, which needs a written authorization (D-0020, D-0024).
- Live values carry their source, the source's own time, when RailSpot obtained them and their
  freshness. Stale data are shown with their age and never used as live; data older than the
  retention set for their source are discarded.
- A run without a live update has "no live information": it is never presented as on time
  (GTFS-Realtime asks consumers not to assume it).
- An invalid feed is rejected whole, and an update that does not match the timetable is rejected
  for its run: neither is partially trusted (provider contract §6).
- CI and the tests never call a live source: fetches run against an in-memory transport (provider
  contract §7).

## Tasks

### S07-C01 — Close the Sprint 6 handoff

- Commit: `docs(ai): record the sprint 6 approval and merge`.

### S07-C02 — Plan the sprint

- Objective: this document and decision D-0049.
- Commit: `docs(product): plan sprint 7 live-data foundations`.

### S07-C03 — Live-update model

- Objective: pure functions that apply a live update to a scheduled run: expected arrivals and
  departures from stated delays or instants, delays propagated to later calls as GTFS-Realtime
  defines, skipped stops, calls without data, cancelled runs; consistency checks; the freshness of
  live data from its age.
- Acceptance: rules documented with their reference; property tests (no stated delay leaves times
  unknown; one delay shifts every later event by the same amount; expected times never go
  backwards; skipped stops keep the propagation).
- Commit: `feat(domain): model live updates of train runs`.

### S07-C04 — GTFS-Realtime trip updates

- Objective: a decoder of GTFS-Realtime feeds into the live-update model, for the trip updates
  RailSpot uses; unsupported entities are counted, never guessed; size and structure are checked.
- Acceptance: field numbers from the published proto; byte sequences checked by hand against the
  Protocol Buffers encoding guide; round trips of synthetic feeds; property tests that malformed
  input only ever raises the typed error.
- Commit: `feat(providers): decode GTFS-Realtime trip updates`.

### S07-C05 — Live-feed poller

- Objective: the provider contract in code: HTTPS to an allow-list, no redirect outside it,
  timeouts, a size limit and a generic user agent; one poller per configured feed with backoff,
  jitter, `Retry-After` and a circuit breaker; typed failures; the registry gate before every
  fetch; feeds configured through `RAILSPOT_LIVE_FEEDS`, empty by default. `httpx2`, already in the
  lockfile for the tests, becomes a dependency of the API.
- Acceptance: tests on an in-memory transport and a fake clock.
- Commit: `feat(providers): poll live feeds under the provider contract`.

### S07-C06 — Train runs with their live state

- Objective: every run of `GET /api/v1/train-runs` carries its live state, the live update with its
  provenance and freshness or the reason there is none; `GET /api/v1/live-feeds` reports the state
  of each configured feed; contract and client regenerated.
- Commit: `feat(api): serve train runs with their live state`.

### S07-C07 — Connections on live times

- Objective: connections use fresh expected times where the live data have them, report cancelled
  and skipped departures, and state the basis of each window; otherwise the schedule, as today.
- Commit: `feat(transfer): assess connections on fresh live times`.

### S07-C08 — Report and handoff

- Objective: ADR-0017, the implementation status of the provider contract, the threat model, the
  registers, this report, the handoff and the pull request.
- Commit: `docs(ai): add the sprint 7 report and handoff`.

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
- Status: **completed and approved by the Project Owner on 2026-11-30**; merged into `main`
  through pull request [AlexTesta00/railspot#7](https://github.com/AlexTesta00/railspot/pull/7).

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

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                             | Outcome                                                                                                                              | Commits              |
| ------- | -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | -------------------- |
| S07-C01 | Close the Sprint 6 handoff       | Approval, option A, merge and commit references on `main` recorded                                                                   | `e686ffb`            |
| S07-C02 | Plan the sprint                  | This plan and decision D-0049                                                                                                        | `747a0f7`            |
| S07-C03 | Live-update model                | Propagation, skipped calls, calls without data, cancellations, consistency checks, freshness; property tests; runs keep a trip id    | `535464f`            |
| S07-C04 | GTFS-Realtime trip updates       | Typed wire reader and decoder; encoding-guide vectors, round trips, random and damaged bytes                                         | `ca96ae2`            |
| S07-C05 | Live-feed poller                 | Registry gate, HTTPS fetcher with the contract's limits, backoff, `Retry-After`, circuit breaker, `RAILSPOT_LIVE_FEEDS`              | `dba9074`            |
| S07-C06 | Train runs with their live state | Live state of every run, `GET /api/v1/live-feeds`, pollers started and stopped with the application; contract and client regenerated | `0bbac3b`            |
| S07-C07 | Connections on live times        | Windows on fresh expected times per side, cancelled and skipped departures, notice; smoke test                                       | `95f73d9`, `0f40814` |
| S07-C08 | Report and handoff               | ADR-0017, decisions D-0050 to D-0053, risk R-22, provider-contract status, threat model, this report, the handoff, the pull request  | the closing commits  |

### Deviations from the plan

- The decoder is a typed Protocol Buffers wire reader of the fields RailSpot uses, not generated
  bindings: they would bring untyped code under mypy strict and two dependencies, one native, for
  a dozen fields (ADR-0017).
- The retries of the provider contract are the poller's schedule rather than retries inside a
  read: with one poller per source, the next read is the retry, and the circuit breaker is the
  cool-down between probes.
- Runs keep the trip id of their timetable, which live updates refer to; it is not shown.
- Added during the sprint: departures that only a delay brings within the window are listed, and
  connections a delay breaks stay in the answer as too short.

## What the work showed

- **The standard is not fully consistent.** The GTFS-Realtime trip-updates page and its reference
  disagree on calls without data; RailSpot follows the reference's worked example (unknown until
  the next stated delay). The format asks consumers to hide deleted trips; RailSpot shows them as
  not running, so that a passenger who looks the run up learns it (ADR-0017).
- **A delay both breaks and makes connections.** In the synthetic Rimini case a 25-minute late
  arrival turns a 4-minute connection into "too short" and brings an 80-minute departure within
  the hour, while a cancelled departure stays listed without an assessment.
- **Nothing changes for passengers until a source is enabled.** Through the container stack,
  Trenord 2931 at Milano Centrale on 2026-12-01 still has eight departures within 30 minutes on
  schedule (five "depend", three "fit"), each now saying why there are no live data (local check,
  not in CI).

## Problems found and solved during the sprint

| Problem                                                                              | Resolution                                                                   |
| ------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| Raw streaming refuses bodies the in-memory transport has already read                | Decoded chunks are read, after any content encoding has been refused         |
| The HTTP client percent-encodes a malformed redirect location instead of refusing it | Such a location fails the host check; one it cannot parse is out of contract |
| A connection whose arrival was live but departure scheduled was noted as scheduled   | The note considers both sides; tested                                        |
| The registry gate on the source repository forced every test double to implement it  | A separate `SourceGate` protocol for the pollers                             |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 8 — web experience

The roadmap's Sprint 8 integrates the design approved from Claude Design, and none is approved
yet. Two options for the Project Owner:

| Option                        | Content                                                                                                                                                                                                                                       |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A. Flows on the neutral style | Italian, accessible, mobile-first views for station search, a train run with its live state, platforms and walks, and connections, on the provisional neutral style; the visual identity replaces it once approved                            |
| B. Design first               | Claude Design delivers the identity and wireframes from the [design brief](../../design/DESIGN_HANDOFF.md) for approval; meanwhile a technical sprint on the scheduled debt (rate limiting, OpenAPI breaking-change detection, OpenTelemetry) |

The Project Owner approved Sprint 7 and chose option A on 2026-11-30.

# ADR-0019: Limits of requests per client

- Status: Accepted (technical rules adopted by the coding agent under D-0066, to be reviewed in the
  architectural supervision)
- Date: 2026-11-30

## Context

Sprint 9 limited passenger reports per client address (D-0061, ADR-0018); every other resource of
the API answered any number of requests. Before RailSpot is reachable by anyone, one client must
not be able to exhaust a small single instance, and the privacy rules of D-0061 must still hold:
client addresses never stored or logged.

## Decision

- **Scope.** Every resource under `/api/v1` is limited per client; `/health` and `/ready` are not,
  because the platform's health checks call them.
- **Rate.** Each client may send bursts of up to **60 requests**, then **2 per second** in the long
  run (`REQUEST_BURST`, `REQUESTS_PER_S`). A person browsing quickly stays well within it; a client
  that keeps sending is slowed down to the steady rate. Reports keep their own, stricter limit of
  six in any ten minutes, on top of this one.
- **Algorithm.** The generic cell rate algorithm in its virtual-scheduling form (ITU-T
  Recommendation I.371): one instant per client, constant time per request, at most
  `burst + floor(d * rate)` requests in any `d` seconds; property tests check that bound and that a
  refused request is admitted once it has waited the time it was given. The reports keep the exact
  sliding window of ADR-0018.
- **Clients.** A client is an IPv4 address or the `/64` network of an IPv6 address, because a
  device or a home receives a whole `/64`. Clients are keyed by an HMAC-SHA-256 under a secret
  drawn when the process starts, in memory only, never stored or logged (D-0061).
- **Memory.** Each limiter keeps its clients in order of their last admission, forgets those whose
  limit is back where it started, and never keeps more than 100 000; beyond that the least recently
  admitted client loses its count. No request scans the table, so a flood of new addresses cannot
  make each request slower.
- **Answer.** A refused request receives `429` with `Retry-After` and the RFC 9457 type
  `urn:railspot:problem:too-many-requests` (reports: `too-many-reports`), documented on every
  resource of the OpenAPI contract; the web application says in Italian that the connection sent
  too many requests and offers to retry.
- **Address.** The API trusts the client address header only when `RAILSPOT_CLIENT_ADDRESS_HEADER`
  names it (D-0064); without it, requests count by peer address.

## Consequences

- Passengers behind one shared address, such as a carrier's NAT, share one limit; the values are
  revisited with real traffic.
- Each API process keeps its own tables: several processes multiply the limits. A shared store
  would be needed before scaling out.
- Floods from many addresses are not stopped by a per-client limit: they need the hosting
  provider's network protections.

## Alternatives considered

- **NGINX `limit_req`**: it stops floods before Python, but keys whole IPv6 addresses, logs the
  addresses of refused clients unless its log level is lowered, and disappears on platforms that
  serve the front end themselves.
- **A sliding window for every request**: exact, but it keeps every instant of every client, so
  memory grows with the limit.
- **A shared store such as Redis**: limits across processes, but a new service to host and secure
  for a single instance.

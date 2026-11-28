# Provider contract

Rules every data-source adapter must follow. Adapters arrive with live data in Sprint 7; this
contract is fixed in advance so that the source study, the data contracts and the adapters agree.
It complements [ADR-0009](adr/0009-data-contracts-and-reference-data.md) and the
[source registry](../../data/reference/sources.json).

## 1. Authorization before code

- One adapter per source; each adapter is tied to exactly one entry of the source registry.
- An adapter may run only when its registry entry has `enabled: true`, which the schema allows only
  when `authorization` is `not-required` (the published licence suffices) or `obtained` (a written
  authorization is on file). A public website is never assumed to be an authorized API.
- No scraping of web pages, no undocumented endpoints, no CAPTCHA, login or rate-limit bypass —
  unless the owner authorizes it in writing and the registry records that authorization.
- Licence obligations (attribution, share-alike, retention limits, commercial restrictions) are
  implemented together with the adapter, not later.

## 2. Isolation and switching off

- Every adapter can be disabled by configuration without a deployment, and a disabled or failing
  adapter never prevents the application from starting or from serving other data.
- Results degrade explicitly: when a source is unavailable the response says which data is missing
  and why, instead of failing as a whole or silently falling back to other data.

## 3. Outbound requests

- HTTPS only, to an allow-list of hosts declared by the adapter (protection against server-side
  request forgery); redirects outside the allow-list are refused.
- Explicit connection and read timeouts on every request; response size limits.
- Retries only for idempotent requests and transient failures (timeouts, HTTP 5xx, HTTP 429), with
  exponential backoff and jitter, a maximum number of attempts, and `Retry-After` honoured.
- A circuit breaker per source opens after repeated failures and probes again after a cool-down.
- Published usage policies and rate limits are respected, with headroom. Requests identify RailSpot
  with a generic user agent and the project URL, never personal data.

## 4. Provenance, time and identity

- Every record an adapter produces carries a provenance object
  ([schema](../../data/schemas/provenance.schema.json)): source id, `retrieved_at`, the source's
  own `observed_at` when it states one, validity bounds, status (`scheduled`, `observed`) and, when
  available, the evidence URL. Adapters never produce `inferred` data; the prediction engine does.
- Source times are parsed with their explicit time zone (Europe/Rome for Italian operators),
  stored in UTC, and keep the service date. Daylight-saving transitions and services running past
  midnight are covered by tests; ambiguous times are rejected or flagged, never guessed.
- Train numbers alone never identify a run: a run is identified by operator, number and service
  date. Station identifiers are mapped through the station catalogue; unknown stations are
  reported, not matched approximately.

## 5. Freshness and caching

- Every cached item keeps its validity. Data past its `valid_until` is served only as stale, with
  its age, and never as real time.
- Cache lifetimes respect the source's terms: some sources forbid storage or limit retention.
- Real-time adapters expose their freshness so that readiness checks and the coverage register can
  report it.

## 6. Errors and observability

- Typed errors distinguish unavailable, rate-limited, unauthorized, invalid payload and
  out-of-contract data. Invalid payloads are rejected, never partially trusted.
- Structured logs without personal data record request outcomes, latencies and circuit-breaker
  state; metrics follow with OpenTelemetry.

## 7. Tests

- Contract tests run against recorded, licence-compatible fixtures validated by the JSON Schemas;
  CI never calls live sources.
- Parsers get property-based tests for malformed input, time zones and edge cases.
- Live smoke tests, if any, are separate from CI, rate-limited and run only for authorized sources.

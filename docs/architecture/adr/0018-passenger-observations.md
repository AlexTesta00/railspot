# ADR-0018: Anonymous passenger observations

- Status: Accepted (the privacy choices are the Project Owner's decisions D-0058 to D-0061; the
  technical rules are adopted by the coding agent, to be reviewed in the architectural supervision)
- Date: 2026-11-30

## Context

No lawful source publishes platform assignments, platform sectors or stopping positions (R-01,
R-17). The source study recommended passenger observations, recorded as `reported` until
validated, and the vision requires a separate consent and limited retention for them. The Project
Owner decided on 2026-11-30 that reports are anonymous (D-0058), kept twelve months (D-0059), about
the platform a train uses and where a coach stopped (D-0060), and protected by an in-memory limit of
reports per client (D-0061).

## Decision

- **What is reported.** The track a run used at a station, as the platform signs name it; or the
  platform sector, by its letter, where the front of the train or a numbered coach stopped. The
  front is what most passengers can see on regional trains without coach numbers, and it is the
  stopping position the geometric engine needs (ADR-0014).
- **What is kept.** The station, the run (timetable, trip, service date and public number), what
  was seen, the minute the report arrived, when it expires and the version of the notice the
  passenger confirmed. No account, device identifier, IP address, user agent or position; the
  minute, not the second, so that the time of a report says little more than the time of the
  train.
- **Which run.** The run of that number due at that station within two hours of the report, on
  today's or yesterday's service date (runs after midnight belong to the day before). No run, or
  several, refuses the report: RailSpot never guesses which run a passenger meant.
- **Confirmation.** A report carries `confirmed: true` and the version of the notice the passenger
  read; another version is refused as outdated, and an end-to-end test checks that the API accepts
  the version the web application shows.
- **Retention.** Twelve calendar months from the minute of arrival, stored with each report; the API
  deletes expired reports when it starts and every six hours, and `railspot-api purge-observations`
  does it on demand.
- **Abuse.** Six reports per client address in any ten minutes. The address is used only in
  memory, as an HMAC-SHA-256 under a secret drawn when the process starts, in a bounded table; it is
  never stored or logged. NGINX overwrites `X-Real-IP` with the client address, and the API trusts
  that header only when `RAILSPOT_CLIENT_ADDRESS_HEADER` names it.
- **Refusals a passenger can act on** carry a machine-readable RFC 9457 type
  (`urn:railspot:problem:no-run-due`, `ambiguous-run`, `outdated-notice`, `too-many-reports`), so that
  the interface explains them in Italian.
- **Use.** Reports are `reported` values of the internal source `railspot-passenger-observations`.
  They are shown to nobody and used in no answer until a later sprint defines and validates how.

## Consequences

- Platforms and stopping positions can start to be learnt once RailSpot is deployed where
  passengers can reach it; until then the table stays empty.
- Anonymity rules out weighting reporters by reliability and following a report up; agreement
  between independent reports will have to stand in for it.
- Each API process keeps its own limit table: several processes multiply the limit.
- Whether anonymous reports are personal data, and which notice they need, is asked of the legal
  opinion of D-0025; no compliance is claimed.

## Alternatives considered

- **Reports linked to accounts**: they would weigh reporters, but need the accounts of Sprint 10
  and make every report personal data.
- **Storing the client address or a stable hash of it**: it would help against abuse, but it is
  personal data kept for a year.
- **Matching the run from the time the passenger states**: more flexible, but a free time invites
  guesses; the time of arrival of the report is a fact.
- **Showing reports to other passengers at once**: useful, but unverified and open to abuse.

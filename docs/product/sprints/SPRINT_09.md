# Sprint 9 — Foundations of passenger observations

- Start: 2026-11-30, after the Project Owner approved Sprint 8 and chose option A of its report.
- Goal: passengers at a pilot station can report what they see, the platform a train uses and
  where a coach stopped, anonymously and with an explicit confirmation; RailSpot keeps each report
  for twelve months, as a value a person stated and nobody verified, and uses none of them in an
  answer until a later sprint validates them.
- Decisions of the Project Owner on 2026-11-30 (D-0058 to D-0061): reports are **anonymous** (no
  account, no device identifier, no IP address and no position are stored); each report is kept
  **twelve months** and then deleted; this first step collects the **platform** a train uses and the
  **position of a coach** (the sector of the platform where it stopped); a **limit of reports per
  address**, kept in memory only and never stored or logged, protects the intake from abuse.
- Why: no lawful source publishes platform assignments, platform sectors or stopping positions
  (R-01, R-17); the source study recommended passenger observations with consent, each recorded as
  `reported` until validated.
- Branch: `feat/s09-observations`, merged into `main` through one pull request.
- Status: **in progress.**

## Rules for this sprint

- Data minimisation: a report holds the station, the run it is about, what was seen, the minute it
  arrived and the version of the notice the passenger confirmed; nothing about the person.
- A report is accepted only with the explicit confirmation of the current notice, only for a run of
  that train that is due at that station around now, and only with well-formed values.
- Reports are `reported` values: never shown to other passengers, never used in an answer, until a
  later sprint defines and validates how to use them.
- Retention is enforced by RailSpot itself, not left to operations: reports older than twelve months
  are deleted on a schedule, and the deletion can also be run by hand.
- No compliance with data-protection law is claimed: the legal opinion of D-0025 is asked to cover
  the observations, and the threat model records what is processed.
- Tests use synthetic reports only.

## Tasks

### S09-C01 — Close the Sprint 8 handoff

- Commit: `docs(ai): record the sprint 8 approval and merge`.

### S09-C02 — Plan the sprint

- Objective: this document and decisions D-0058 to D-0061.
- Commit: `docs(product): plan sprint 9 passenger observations`.

### S09-C03 — Observation model

- Objective: the two kinds of report with their rules (track, coach and sector formats, a coach
  position needs its track), the run a report is about, the minute it is kept at, and the twelve
  calendar months of retention.
- Acceptance: property tests for the retention arithmetic (month ends, leap years) and the rules.
- Commit: `feat(domain): model anonymous passenger observations`.

### S09-C04 — Storage and retention

- Objective: a table of observations apart from the reference and timetable data (reversible
  migration 0005), a store that adds reports and deletes the expired ones, a background task of the
  API that deletes them every few hours, and a command to do it by hand; the internal source
  `railspot-passenger-observations` in the registry.
- Commit: `feat(api): store observations and delete them after twelve months`.

### S09-C05 — Intake

- Objective: `POST /api/v1/observations` with the confirmation of the current notice; the run is
  resolved from the train number and the station among the runs due there around now; problems a
  passenger can fix carry a machine-readable type; a limit of reports per client address, keyed by
  a per-process secret hash and kept in memory only; NGINX passes the client address in a header
  it overwrites, which the API trusts only when configured to.
- Commit: `feat(api): accept anonymous observations at a station`.

### S09-C06 — Reporting in the web application

- Objective: on a station page, a form to report the platform of a train or the position of one of
  its coaches, with the notice and the confirmation, and Italian messages for every outcome.
- Commit: `feat(web): let passengers report what they see at a station`.

### S09-C07 — End-to-end and accessibility

- Objective: the reporting flow end to end on synthetic answers, axe on the form and its outcomes,
  the container smoke test for the intake.
- Commit: `test(e2e): cover passenger reports`.

### S09-C08 — Report and handoff

- Objective: an ADR, the threat model and privacy notes, the registers, this report, the handoff
  and the pull request.
- Commit: `docs(ai): add the sprint 9 report and handoff`.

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
- Status: **completed and approved by the Project Owner on 2026-11-30**; merged into `main`
  through pull request [AlexTesta00/railspot#9](https://github.com/AlexTesta00/railspot/pull/9).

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

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                             | Outcome                                                                                                                                           | Commits             |
| ------- | -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------- |
| S09-C01 | Close the Sprint 8 handoff       | Approval, option A, merge and commit references on `main` recorded                                                                                | `47cb461`           |
| S09-C02 | Plan the sprint                  | This plan and the Project Owner's decisions D-0058 to D-0061                                                                                      | `c3e0044`           |
| S09-C03 | Observation model                | Two kinds of report, tracks as the signs name them, the front or a numbered coach, twelve calendar months; property tests                         | `54b1295`           |
| S09-C04 | Storage and retention            | Table apart from other data (migration 0005) with consistency constraints; deletion at start, every six hours and on demand; internal source      | `bea3700`           |
| S09-C05 | Intake                           | `POST /api/v1/observations`; the one run due now; machine-readable refusals; six reports per client in ten minutes, keyed in memory; NGINX header | `97a7fc9`           |
| S09-C06 | Reporting in the web application | Form on the station page with the notice and the confirmation, Italian checks and a message for every result                                      | `c69f533`           |
| S09-C07 | End-to-end and accessibility     | The reporting flow on synthetic answers with axe; the notice version checked against the real API; smoke test through NGINX                       | `8699a7c`           |
| S09-C08 | Report and handoff               | ADR-0018, decisions D-0062 to D-0065, risk R-23, threat model, this report, the handoff and the pull request                                      | the closing commits |

### Deviations from the plan

- A coach position can name the **front of the train** as well as a numbered coach: regional
  trains rarely number their coaches, and the front is the stopping position the geometric engine
  needs.
- NGINX now overwrites `X-Real-IP` with the client address, and the API trusts it only when
  configured to: without it, the API saw the proxy's address and every passenger would have shared
  one limit.
- Refusals carry machine-readable problem types (D-0063), the first step of the reason codes that
  D-0055 asked for.

## What the work showed

- **Reports need RailSpot online.** The intake, the storage and the deletion work, but no passenger
  can reach them until RailSpot is deployed: statistics on platforms and stopping positions wait for
  a hosting decision.
- **Tracks have many names.** The maps write "1 Est", "2Ovest", "20bis" or "10 - 11"; the form
  accepts what the signs show and suggests the mapped names.
- **The proxy hid the client.** NGINX did not pass the client address, so a per-client limit would
  have counted all passengers as one.

## Problems found and solved during the sprint

| Problem                                                                       | Resolution                                                           |
| ----------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| Sorting the source registry broke tests that rely on its order                | The new entry is inserted next to the other internal source          |
| The client is typed as if every 422 were a problem; validation errors are not | The web reads the problem type defensively; other bodies are invalid |
| A duplicated synthetic trip kept its trip id, so it was not ambiguous         | A distinct trip id in the test                                       |
| A lone purge method made the command-line tool depend on the intake's inputs  | Retention became a use case of its own                               |
| Commit bodies with a line starting "word:" were read as footers               | Reworded before publishing                                           |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 10

| Option                          | Content                                                                                                                                                                                                                        |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A. Ready for a private beta     | Hosting options with their costs for the Project Owner's decision (ADR), then staging once approved; general rate limiting, deployment workflow, image scanning, a privacy page; so that real reports and real users can start |
| B. Accounts (roadmap Sprint 10) | Authentication through an established provider (a provider and cost decision), profile and preferences such as step-free walks, consent records                                                                                |

The Project Owner approved Sprint 9 and chose option A on 2026-11-30.

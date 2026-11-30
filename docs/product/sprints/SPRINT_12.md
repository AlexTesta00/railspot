# Sprint 12 — Screens to come and the installable application

- Start: 2026-11-30, after the Project Owner approved Sprint 11 and chose option A of its report
  (D-0076).
- Goal: the flows that RailSpot cannot answer yet get their design, approved by the Project Owner,
  so that each can be built as soon as its data exist; and the web application becomes installable
  and keeps the last result of each search for the moments without a network.
- Why: the application is designed before it is deployed (D-0071); passengers lose the network in
  underpasses and on trains, exactly when they need the last answer (journey 5 of the design
  brief).
- Out of scope: building the screens whose data do not exist (coach positions, steps of a walk,
  live updates); notifications; accounts.
- Branch: `feat/s12-screens`, merged into `main` through one pull request.
- Status: **in progress.**

## Rules for this sprint

- The screens follow the approved identity and its tokens (ADR-0022); what depends on data that do
  not exist is drawn as illustrative and says so, and each screen shows what it says today.
- Uncertainty stays honest: ranges, never a single point; unknowns with their reason; no promise
  that a connection will be made, and nothing that suggests running.
- The installable application adds no third-party service: its files are RailSpot's, served under
  the same Content Security Policy.
- Results kept for offline use stay on the passenger's device, are always shown with their age and
  are never presented as current; the privacy page says what is kept, for how long and how to
  delete it. How long is the Project Owner's call.
- No new dependency when a small, tested module of RailSpot's own does the job.

## Tasks

### S12-C01 — Close the Sprint 11 handoff

- Commit: `docs(ai): record the sprint 11 approval and merge`.

### S12-C02 — Plan the sprint

- Objective: this document and decision D-0076.
- Commit: `docs(product): plan sprint 12 screens to come`.

### S12-C03 — Screens to come

- Objective: on the design canvas, mobile screens with their states for: where to wait for a coach
  on the platform diagram, with ranges and doors, and what the screen says today; the step-by-step
  walk between two platforms; trip monitoring with the alerts of a change; the last result without
  a network; the installed application. The Project Owner approves them.

### S12-C04 — Installable application

- Objective: a web app manifest in Italian with the identity's colours and icons made from the
  mark, so that browsers offer to install RailSpot.
- Commit: `feat(web): make the application installable`.

### S12-C05 — The last result without a network

- Objective: a service worker of RailSpot's own that keeps the application and the last answer of
  each search on the device, for the time the Project Owner decides; without a network the
  interface shows that answer with its age; the privacy page says what is kept and how to delete
  it.
- Commit: `feat(web): keep the last results for use without a network`.

### S12-C06 — Tests

- Objective: unit tests of what is kept and for how long; end-to-end tests offline and of the
  manifest; accessibility of the new states.
- Commit: `test(e2e): cover the application without a network`.

### S12-C07 — Report and handoff

- Objective: the decisions and ADR, the registers, this report, the handoff and the pull request.
- Commit: `docs(ai): add the sprint 12 report and handoff`.

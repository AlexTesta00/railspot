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
- Status: **completed and approved by the Project Owner on 2026-11-30**; merged into `main`
  through pull request [AlexTesta00/railspot#12](https://github.com/AlexTesta00/railspot/pull/12).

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

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                              | Outcome                                                                                                                                                                                           | Commits               |
| ------- | --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| S12-C01 | Close the Sprint 11 handoff       | Approval, option A, merge and commit references on `main` recorded; the roadmap gave Sprint 12 to the screens to come                                                                             | `7070a1c`             |
| S12-C02 | Plan the sprint                   | This plan and decision D-0076                                                                                                                                                                     | `7e92653`             |
| S12-C03 | Screens to come                   | Six screens on the design canvas, approved by the Project Owner (D-0077): where to wait (an example and what it says today), the step-by-step walk, trip monitoring, without a network, installed | the canvas, `eb7588d` |
| S12-C04 | Installable application           | A manifest built from the catalogue and the tokens; plain and adaptive icons rendered from the mark                                                                                               | `ec78183`             |
| S12-C05 | The last result without a network | A service worker of RailSpot's own: the application opens without a network, the last answers are shown with their time; 50 answers, 24 hours, on the device only (D-0078, ADR-0023)              | `698c521`             |
| S12-C06 | Tests                             | Unit tests of what is kept and for how long; the manifest and the offline behaviour in Chromium                                                                                                   | `0027b60`             |
| S12-C07 | Report and handoff                | Decision D-0079, ADR-0023, the threat model, this report, the handoff and the pull request                                                                                                        | the closing commits   |

### Deviations from the plan

- **The offline behaviour was also checked against NGINX.** The end-to-end tests run on the Vite
  preview; a run in Chromium against the container stack confirmed the registration, the kept
  answer of the 2931 and the banner without a network.
- **The design canvas's built-in browser cannot run a service worker**, so the offline mode is
  tried in a browser such as Chrome or Safari.

## What the work showed

- **The step-by-step walk is within reach.** Of the screens to come it is the only one whose data
  RailSpot already has: the walkway graph from OpenStreetMap holds the steps; only the API does not
  return them yet.
- **The others wait for data.** Where to wait needs formations, stopping positions and sectors;
  trip monitoring needs an authorized live source; the screens say so today.
- **An honest offline mode is small** once every answer can carry its time: a hundred lines of
  rules and wiring, no dependency.
- **Synthetic test routes and service workers do not mix**: the flows block the service worker,
  and one spec allows it to test the offline behaviour.

## Problems found and solved during the sprint

| Problem                                                                           | Resolution                                                                                                 |
| --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| A module shared with the application would make the service worker import a chunk | The service worker bundles its own rules; the header is repeated in the application and compared by a test |
| Playwright's page routes do not see the requests a service worker makes           | The flows block the service worker; the offline spec allows it                                             |
| jsdom's Blob is not accepted by Node's Response                                   | Answers are copied through an ArrayBuffer                                                                  |
| Vite 8 deprecates `rollupOptions`                                                 | `rolldownOptions`                                                                                          |
| NGINX's `mime.types` has no type for `.webmanifest`                               | A location sets `application/manifest+json`                                                                |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 13

| Option                          | Content                                                                                                                                                                                                      |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A. Step-by-step walks           | The API returns the steps of a walk from the OpenStreetMap walkway graph (corridors, stairs, escalators, lifts, lengths, levels), and the station page shows them as designed; checked on the pilot stations |
| B. Accounts (roadmap Sprint 13) | Authentication through an established provider (a provider and cost decision), profile and preferences such as step-free walks and walking pace, consent records                                             |

The Project Owner approved Sprint 12 and chose option A on 2026-11-30.

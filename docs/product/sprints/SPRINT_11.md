# Sprint 11 — Design: identity and design system

- Start: 2026-11-30, after the Project Owner approved Sprint 10 and chose option A of its report
  (D-0072).
- Goal: RailSpot gets a visual identity and a design system of its own, approved by the Project
  Owner, and the web application adopts them in place of the provisional neutral style, for every
  state of every existing screen.
- Decision of the Project Owner on 2026-11-30: a new design system made for RailSpot, not one of
  the design systems of other projects in the account (D-0072).
- Why: the application is designed before it is deployed (D-0071); the brief for Claude Design is in
  [`docs/design/DESIGN_HANDOFF.md`](../../design/DESIGN_HANDOFF.md).
- Out of scope: new features (coach positions stay unknown until a source exists), maps, the
  installable application, accounts.
- Branch: `feat/s11-design`, merged into `main` through one pull request.
- Status: **completed and approved by the Project Owner on 2026-11-30**; merged into `main`
  through pull request [AlexTesta00/railspot#11](https://github.com/AlexTesta00/railspot/pull/11).

## Rules for this sprint

- Claude Design, on a design canvas in Claude, proposes; the Project Owner approves the identity
  before any of it is implemented (AGENTS.md §12).
- RailSpot must not look like a railway operator or a station operator: no colours, logos or
  lettering of theirs.
- Fonts only under open licences, served by RailSpot itself (the CSP allows no other origin); adding
  their licence to the dependency policy is the Project Owner's call (D-0022).
- WCAG 2.2 AA by construction: every pair of colours used for text is tested for contrast, a state
  is never told by colour alone, primary targets are at least 44 px, layouts reflow at 320 px.
- Copy stays in the Italian catalogue; a wording the design changes is part of what the Project
  Owner approves. Behaviour does not change.
- Mock-ups use real scheduled data or say they are illustrative.

## Tasks

### S11-C01 — Close the Sprint 10 handoff

- Commit: `docs(ai): record the sprint 10 approval and merge`.

### S11-C02 — Plan the sprint

- Objective: this document and decision D-0072.
- Commit: `docs(product): plan sprint 11 design`.

### S11-C03 — Identity directions

- Objective: three directions on the design canvas, each with its palette and contrasts, type,
  wordmark, the train and connection screens on real scheduled data and the platform diagram; the
  Project Owner chooses one.
- Acceptance: the Project Owner's choice recorded as a decision.

### S11-C04 — Design system

- Objective: the chosen direction as design tokens (W3C Design Tokens Community Group format) in
  `packages/design-tokens/`, built into CSS custom properties for the web application, with a test
  of the contrast of every text pair; component specifications on the canvas.
- Commit: `feat(design): add the railspot design tokens`.

### S11-C05 — Screens

- Objective: mock-ups of every existing screen in every state (home, stations, station page with
  platforms, walks and the report form, trains, connections, privacy, not found), approved by the
  Project Owner.

### S11-C06 — Implementation

- Objective: the web application takes the tokens, the self-hosted fonts and the component styles;
  the neutral style goes.
- Commit: `feat(web): adopt the railspot design system`.

### S11-C07 — Accessibility and end-to-end

- Objective: axe on every page, reflow at 320 px, keyboard paths, contrast tests; the end-to-end
  tests follow the new markup.
- Commit: `test(e2e): cover the designed screens`.

### S11-C08 — Report and handoff

- Objective: the ADR on the design system, the registers, this report, the handoff and the pull
  request.
- Commit: `docs(ai): add the sprint 11 report and handoff`.

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                         | Outcome                                                                                                                                                                              | Commits              |
| ------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------- |
| S11-C01 | Close the Sprint 10 handoff  | Approval, option A, merge and commit references on `main` recorded                                                                                                                   | `4b35b78`            |
| S11-C02 | Plan the sprint              | This plan and decision D-0072, a design system made for RailSpot                                                                                                                     | `a5b06e6`            |
| S11-C03 | Identity directions          | Three directions on the design canvas with palettes, contrasts, type, wordmarks and the train and connection screens on real scheduled data; the Project Owner chose "Segnaletica"   | the canvas, D-0073   |
| S11-C04 | Design system                | Design tokens in the W3C format with the CSS generated from them and a check of 19 contrast pairs; Atkinson Hyperlegible served by RailSpot under OFL-1.1 (D-0074, D-0075, ADR-0022) | `a870dea`, `206c9f7` |
| S11-C05 | Screens                      | Designed in the application itself on the approved identity, for the Project Owner to review in the local stack                                                                      | with S11-C06         |
| S11-C06 | Implementation               | The neutral style replaced: the brand band, the mark and favicon, cards, 44 px controls, badges with label and icon for connection states, a margin bar that shows zero              | `c728592`            |
| S11-C07 | Accessibility and end-to-end | Every page reflows at 320 px; the WCAG 2.2 A and AA checks pass on the new styles                                                                                                    | `e4d2bc7`            |
| —       | Licence check                | The check now covers the dependencies of every workspace package: 690 instead of 493, all within the policy                                                                          | `1d7961a`            |
| S11-C08 | Report and handoff           | This report, the handoff, the registers and the pull request                                                                                                                         | the closing commits  |

### Deviations from the plan

- **Screens designed in the application.** Once the Project Owner had chosen the identity on the
  canvas, the remaining screens were designed directly in the web application on its tokens, rather
  than drawn again as mock-ups; the Project Owner reviews them in the local stack.
- **Wording.** The states of a connection now open with a short label ("Ci sta", "Dipende",
  "Troppo stretta"), so their explanations no longer repeat it.
- **An unplanned fix.** The licence check had never listed the dependencies of the workspace
  packages; it does now.

## What the work showed

- **A design canvas with real data decides faster.** The three directions, each with the same two
  screens on the 2931's real timetable, were compared and chosen in one round.
- **Accessibility can be checked at the token level.** Every pair of colours used for text and
  controls has a tested minimum contrast before any screen uses it; the lowest is 5.0:1 for the
  uncertain orange on white.
- **The licence check had a blind spot.** pnpm lists only the root's dependencies unless asked for
  every workspace package: the web application's were never checked, although they all comply.
- **Atkinson Hyperlegible fits a station.** Its distinct figures (a slashed zero, a clear one and
  seven) serve times and platform numbers read in a hurry.

## Problems found and solved during the sprint

| Problem                                                                     | Resolution                                                            |
| --------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| The web image did not copy the new token package, so its build failed       | The Dockerfile copies the package with the others                     |
| A badge followed by its sentence was read as one run-on phrase              | A full stop hidden from view after the label                          |
| A bar computed inside the connection card had a branch no state could reach | A component of its own, tested on ranges above, across and below zero |
| jsdom writes `0%` for `0.0%`                                                | The tests expect the normalised values                                |
| Waiting for the network to be idle is discouraged in Playwright             | The reflow test waits until no loading state is left                  |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 12

| Option                          | Content                                                                                                                                                                                                                                      |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A. Design the screens to come   | On the canvas, the flows that do not exist yet: where to wait for a coach on the platform diagram with its ranges, the step-by-step walk, trip monitoring with change alerts, the last result kept offline; then the installable application |
| B. Accounts (roadmap Sprint 12) | Authentication through an established provider (a provider and cost decision), profile and preferences such as step-free walks and walking pace, consent records                                                                             |

The Project Owner approved Sprint 11 and chose option A on 2026-11-30.

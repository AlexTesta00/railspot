# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 12 — screens to come and the installable application (2026-11-30)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                             |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 11 on 2026-11-30 and chose option A (D-0076); pull request #11 was merged. On the design canvas the Project Owner approved the screens to come (D-0077) and decided that results are kept on the device for at most 24 hours and 50 answers (D-0078). Plan and report: [`SPRINT_12.md`](../product/sprints/SPRINT_12.md).       |
| Objective     | The flows RailSpot cannot answer yet designed and approved; the web application installable, opening and showing its last results without a network, honestly dated.                                                                                                                                                                                              |
| Branch        | `feat/s12-screens`, merged into `main` on 2026-11-30 through pull request [AlexTesta00/railspot#12](https://github.com/AlexTesta00/railspot/pull/12) (rebase and merge) after the Project Owner approved the sprint.                                                                                                                                              |
| Commit SHA    | Work baseline `0027b60`; this handoff and the sprint report are `9c6fd66`, the head of `main` after the merge. All eight pull-request checks passed on the branch head.                                                                                                                                                                                           |
| Files changed | 37 files: the manifest plugin, the icons and their generator, the service worker with its rules and their tests, the saved-result banner, the privacy page and the Italian catalogue in `apps/web`; the NGINX type of the manifest; the installability and offline end-to-end tests; ADR-0023, the design brief, the threat model, `AGENTS.md` and the registers. |
| Decisions     | D-0076 to D-0078 (approved by the Project Owner); D-0079 (adopted); ADR-0023 (accepted) ([`DECISIONS.md`](DECISIONS.md)). The screens: <https://claude.ai/artifact/God9ci73g6T65iFF9CcBjG#page-schermate> (private to the Project Owner).                                                                                                                         |

### Tests executed

| Gate                                               | Local run (macOS arm64, PostGIS under emulation, 2026-11-30)                                                                                                                                                         | GitHub Actions                                    |
| -------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| Format, lint (3 import contracts kept), type-check | PASS, the service worker's own WebWorker project included                                                                                                                                                            | Checks of the pull request head                   |
| Dependency licences                                | PASS: 690 packages, 2 waived, 0 violations; no new dependency                                                                                                                                                        | Checks of the pull request head                   |
| Unit, property, contract, database tests           | PASS: 742 pytest with the database (coverage 98.5%); 134 Vitest (web coverage 99.5% of statements), the offline rules at 100%                                                                                        | PostGIS service, mandatory                        |
| End-to-end and accessibility                       | PASS: 42/42 in desktop and mobile Chromium, with the manifest, the offline application and the WCAG 2.2 A and AA checks                                                                                              | Checks of the pull request head                   |
| Container stack                                    | PASS: NGINX serves `/sw.js` (no-cache), the manifest with its type and the icons; in Chromium the service worker kept the 2931's answer and showed it with its time without a network; no client address in the logs | Container jobs of CI and of the security workflow |

### Open problems

1. **Screens waiting for data**: where to wait needs formations, stopping positions and sectors;
   trip monitoring needs an authorized live source; the step-by-step walk only needs the API to
   return the steps it already computes over.
2. **The built-in browser of the desktop app runs no service worker**: the offline mode is tried in
   Chrome or Safari.
3. **Answers kept on the device**: the legal opinion of D-0025 is asked about their notice.
4. **Nothing is deployed** (D-0071): hosting is decided once the application is complete.
5. **Carried over**: limits per process and per address (ADR-0019); fixable-only image scanning and
   Renovate not installed; English explanations of the API besides the problem types; no live
   source, platforms, formations or coach positions; walking speeds (R-21); map quality (R-20);
   manual data refresh (Trenord from 2026-12-13); decisions D-0025, D-0022, D-0003, D-0010, D-0015,
   D-0016.

### Review requested

- **Claude** — independent review of `git diff main...feat/s12-screens`, with priority on: what the
  service worker keeps, for how long and what it never keeps; that a kept answer is never shown as
  current; the update of cached files across releases; the manifest and icons; the privacy page
  against the code.
- **ChatGPT** — architectural supervision of ADR-0023, and the choice for Sprint 13.
- **Project Owner** — approve Sprint 12 and choose the Sprint 13 option.

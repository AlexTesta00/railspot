# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 11 — design: identity and design system (2026-11-30)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Context       | The Project Owner approved Sprint 10 on 2026-11-30, chose option A and a design system made for RailSpot (D-0072); pull request #10 was merged. On the design canvas the Project Owner chose the identity "Segnaletica" and approved fonts under OFL-1.1 (D-0073, D-0074). Plan and report: [`SPRINT_11.md`](../product/sprints/SPRINT_11.md).                                                                                 |
| Objective     | A visual identity and a design system of RailSpot's own, approved by the Project Owner, adopted by the web application in place of the neutral style, accessible by construction.                                                                                                                                                                                                                                              |
| Branch        | `feat/s11-design`, pull request [AlexTesta00/railspot#11](https://github.com/AlexTesta00/railspot/pull/11), based on `main` at `7dc231a`.                                                                                                                                                                                                                                                                                      |
| Commit SHA    | Work baseline `f0fbe19`; the closing commits follow it as the head of the pull request, whose checks validate the whole branch.                                                                                                                                                                                                                                                                                                |
| Files changed | 36 files: the design tokens and their generated CSS in `packages/design-tokens`, the token check with its unit and property tests in `tools`, the fonts and the restyled shell, styles and components of `apps/web` with their tests, the favicon, the web image, the reflow test, the licence check that now covers every workspace package, ADR-0022, the design brief, the licence register, `AGENTS.md` and the registers. |
| Decisions     | D-0072 to D-0074 (approved by the Project Owner); D-0075 (adopted); ADR-0022 (accepted) ([`DECISIONS.md`](DECISIONS.md)). The design canvas: <https://claude.ai/artifact/God9ci73g6T65iFF9CcBjG> (private to the Project Owner).                                                                                                                                                                                               |

### Tests executed

| Gate                                                          | Local run (macOS arm64, PostGIS under emulation, 2026-11-30)                                                                             | GitHub Actions                                    |
| ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| Format, lint (3 import contracts kept), type-check, workflows | PASS                                                                                                                                     | Checks of the pull request head                   |
| Dependency licences                                           | PASS: 690 packages (the check now lists every workspace package), 2 waived, 0 violations; the two font packages under OFL-1.1            | Checks of the pull request head                   |
| Unit, property, contract, database tests                      | PASS: 742 pytest with the database (coverage 98.5%), the token check included; 114 Vitest (web coverage 99.5% of statements)             | PostGIS service, mandatory                        |
| Design tokens                                                 | PASS: 49 tokens, 19 contrast pairs met (lowest 5.0:1 for text, 3.7:1 for field borders)                                                  | Run by the tooling tests                          |
| End-to-end and accessibility                                  | PASS: 38/38 in desktop and mobile Chromium, with WCAG 2.2 A and AA checks and the 320 px reflow of every page                            | Checks of the pull request head                   |
| Container stack and image scan                                | PASS: the web image builds with the tokens and fonts and serves the new design; Grype finds no high or critical vulnerability with a fix | Container jobs of CI and of the security workflow |

### Open problems

1. **Screens still to design**: where to wait for a coach on the platform diagram, the step-by-step
   walk, trip monitoring, the last result offline and the landing page exist only in the brief.
2. **Review of the implemented screens**: the Project Owner reviews them in the local stack; the
   canvas holds the three directions, not every screen.
3. **Nothing is deployed** (D-0071): hosting is decided once the application is complete.
4. **Carried over**: limits per process and per address (ADR-0019); fixable-only image scanning and
   Renovate not installed; the legal opinion of D-0025 on anonymity and the privacy page; English
   explanations of the API besides the problem types; no live source, platforms, formations or
   coach positions; walking speeds (R-21); map quality (R-20); manual data refresh (Trenord from
   2026-12-13); decisions D-0025, D-0022, D-0003, D-0010, D-0015, D-0016.

### Review requested

- **Claude** — independent review of `git diff main...feat/s11-design`, with priority on: the token
  check (format, the contrast formula and its pairs, the CSS drift); that no state is told by colour
  alone; focus visibility on the header and on light grounds; the reflow test; the font licences in
  the notices; the licence check's coverage of every workspace package.
- **ChatGPT** — architectural supervision of ADR-0022, and the choice for Sprint 12.
- **Project Owner** — review the screens in the local stack, approve Sprint 11 and choose the
  Sprint 12 option.

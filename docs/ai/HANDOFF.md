# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 9 — passenger observations (2026-11-30)

| Field         | Value                                                                                                                                                                                                                                                                                                                                     |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 8 on 2026-11-30, chose option A and decided the privacy rules of observations (D-0058 to D-0061); pull request #8 was merged. Plan and report: [`SPRINT_09.md`](../product/sprints/SPRINT_09.md).                                                                                                       |
| Objective     | Anonymous reports of passengers at a station, the platform of a train or where its front or a numbered coach stopped, confirmed against a versioned notice, kept twelve months, protected by a per-client limit, and used in no answer until validated.                                                                                   |
| Branch        | `feat/s09-observations`, merged into `main` on 2026-11-30 through pull request [AlexTesta00/railspot#9](https://github.com/AlexTesta00/railspot/pull/9) (rebase and merge) after the Project Owner approved the sprint.                                                                                                                   |
| Commit SHA    | Work baseline `8699a7c`; this handoff and the sprint report are `87864cc`, the head of `main` after the merge. All seven pull-request checks passed on the branch head.                                                                                                                                                                   |
| Files changed | 59 files: the observation model, store, migration 0005, intake, retention, rate limiter and resource in `apps/api` with their tests, the registry entry and study section, NGINX and Compose settings, the report form of the web application with its tests, the end-to-end flow and smoke test, ADR-0018, and the guides and registers. |
| Decisions     | D-0058 to D-0061 (approved by the Project Owner); ADR-0018 (accepted); D-0062 to D-0065 ([`DECISIONS.md`](DECISIONS.md)); risk R-23.                                                                                                                                                                                                      |

### Tests executed

| Gate                                               | Local run (macOS arm64, PostGIS under emulation, 2026-11-30)                                                                       | GitHub Actions                  |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| Format, lint (3 import contracts kept), type-check | PASS                                                                                                                               | Checks of the pull request head |
| Dependency licences                                | PASS: 493 packages, 2 waived, 0 violations; no new dependency                                                                      | Checks of the pull request head |
| Unit, property, contract, database tests           | PASS: 703 pytest with the database (coverage 98.5%); 101 Vitest (web coverage 99.5% of statements)                                 | PostGIS service, mandatory      |
| End-to-end and accessibility                       | PASS: 24/24 in desktop and mobile Chromium; the notice version accepted by the real API                                            | Checks of the pull request head |
| Container stack                                    | PASS: migration 0005, purge at start, six refused reports then 429 with `Retry-After` through NGINX (the client address is passed) | Smoke test extended             |

### Open problems

1. **No reports until RailSpot is online**: the intake works, but passengers cannot reach it before
   a deployment, which needs a hosting decision.
2. **Anonymity and notice to confirm**: the legal opinion of D-0025 is asked whether anonymous
   reports are personal data and which notice they need; no compliance is claimed.
3. **Reports are unverified** (R-23): agreement rules and robust statistics come before any use.
4. **Per-process limits**: several API processes multiply the per-client limit; general rate
   limiting comes with the hosting decision.
5. **Carried over**: no visual identity yet; English explanations of the API besides the new
   problem types; no live source, platforms, formations or coach positions; walking speeds (R-21);
   map quality (R-20); manual data refresh (Trenord from 2026-12-13); decisions D-0025, D-0022,
   D-0003, D-0010, D-0015, D-0016; Renovate not installed.

### Review requested

- **Claude** — independent review of `git diff main...feat/s09-observations`, with priority on:
  that nothing about the person can be stored or logged; the run-matching rule and its time
  window; the retention arithmetic and the purge; the rate limiter's keys and bounds; the trust of
  the client-address header.
- **ChatGPT** — architectural supervision of ADR-0018, and the choice for Sprint 10.
- **Project Owner** — approve Sprint 9 and choose the Sprint 10 option; consider the hosting
  decision that real reports need.

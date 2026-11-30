# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 13 — step-by-step walks (2026-11-30)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                                         |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 12 on 2026-11-30 and chose option A (D-0080); pull request #12 was merged. Plan and report: [`SPRINT_13.md`](../product/sprints/SPRINT_13.md).                                                                                                                                                                                              |
| Objective     | Walks between two platforms told step by step from the OpenStreetMap walkway graph, as far as the map says, shown as on the approved screen and checked on the eight pilot stations.                                                                                                                                                                                          |
| Branch        | `feat/s13-walk-steps`, pull request [AlexTesta00/railspot#13](https://github.com/AlexTesta00/railspot/pull/13), based on `main` at `9c6fd66`.                                                                                                                                                                                                                                 |
| Commit SHA    | Work baseline `65cbef4`; the closing commits follow it as the head of the pull request, whose checks validate the whole branch.                                                                                                                                                                                                                                               |
| Files changed | 33 files: the incline and passage of arcs, version 2 of the stored layout, the walk steps with their unit and property tests, the walk resource and its contract and client in `apps/api` and `packages/api-client`; the walk route and its texts in `apps/web` with unit and end-to-end tests; ADR-0024, the risk register, the design brief, `AGENTS.md` and the registers. |
| Decisions     | D-0080 (approved by the Project Owner); D-0081 and D-0082 (adopted); ADR-0024 (accepted) ([`DECISIONS.md`](DECISIONS.md)).                                                                                                                                                                                                                                                    |

### Tests executed

| Gate                                               | Local run (macOS arm64, PostGIS under emulation, 2026-11-30)                                                                                        | GitHub Actions                                |
| -------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| Format, lint (3 import contracts kept), type-check | PASS                                                                                                                                                | Checks of the pull request head               |
| Dependency licences                                | PASS: 690 packages, 2 waived, 0 violations; no new dependency                                                                                       | Checks of the pull request head               |
| Unit, property, contract, database tests           | PASS: 765 pytest with the database (coverage 98.6%), the walk steps at 100% with property tests; 140 Vitest (web coverage 99.6% of statements)      | PostGIS service, mandatory                    |
| End-to-end and accessibility                       | PASS: 42/42 in desktop and mobile Chromium, the station flow reading the steps                                                                      | Checks of the pull request head               |
| Pilot stations                                     | 8 layouts re-imported from the local extracts; 38 walks read: through stations as designed; map gaps at Bologna Centrale and Napoli Centrale (R-20) | Not run: the extracts stay off the repository |
| Container stack                                    | PASS: through NGINX, Roma Termini 1 to 2 reads stairs down, 14 m of underpass, stairs up                                                            | Container jobs of CI                          |

### Open problems

1. **Implausible walks**: where the map lacks a connection a walk can be absurd (3.6 km along seven
   platforms at Napoli Centrale) or missing (Bologna Centrale); a plausibility check is proposed
   (R-20).
2. **Lifts in the shortest walk**: the graph weighs length, so a walk takes a lift where it is
   shortest even when stairs exist; weighing the wait needs data.
3. **What the steps cannot say**: walking time per step, levels, sectors and landmarks; where along
   the platform the walk starts.
4. **The local database holds the re-imported layouts**; other databases keep version 1 layouts,
   which read without inclines or passages until they are re-imported.
5. **Carried over**: nothing deployed (D-0071); limits per process and per address (ADR-0019);
   fixable-only image scanning and Renovate not installed; the legal opinion of D-0025; English
   explanations of the API besides the problem types; no live source, platforms, formations or
   coach positions; walking speeds (R-21); manual data refresh (Trenord from 2026-12-13); decisions
   D-0025, D-0022, D-0003, D-0010, D-0015, D-0016.

### Review requested

- **Claude** — independent review of `git diff main...feat/s13-walk-steps`, with priority on: the
  parsing of `incline` and its reversal against the way; the rules for lifts taken and for links;
  that the steps add up to the walk; the reading of version 1 layouts; the Italian wording of every
  step.
- **ChatGPT** — architectural supervision of ADR-0024, the plausibility check proposed for R-20,
  and the choice for Sprint 14.
- **Project Owner** — approve Sprint 13 and choose the Sprint 14 option; the steps can be tried in
  the local stack on the pilot stations.

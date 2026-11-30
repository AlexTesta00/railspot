# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 14 — plausible walks (2026-11-30)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 13 on 2026-11-30 and chose option A (D-0083); pull request #13 was merged. On the measured walks of the eight pilot stations the Project Owner chose the bound of a plausible walk (D-0084). Plan and report: [`SPRINT_14.md`](../product/sprints/SPRINT_14.md).                                                                                                                                                                                                                                                             |
| Objective     | Walks between two platforms checked against the straight distance between them; a walk the map makes implausible withheld and said so, on the station page and in the connections; the gaps of each pilot station's map listed for OpenStreetMap's contributors.                                                                                                                                                                                                                                                                                               |
| Branch        | `feat/s14-plausible-walks`, pull request [AlexTesta00/railspot#14](https://github.com/AlexTesta00/railspot/pull/14), based on `main` at `00afe66`.                                                                                                                                                                                                                                                                                                                                                                                                             |
| Commit SHA    | Work baseline `987dd5a`; the closing commits follow it as the head of the pull request, whose checks validate the whole branch.                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Files changed | 38 files: the plausibility check, the distance between platforms, the map gaps and their property tests in the domain; the walk and connection use cases, the report of the gaps and the `map-gaps` command; the walk check and the implausible pairs in the API, the contract and the client; the Italian texts of the station page and of the connection cards with their tests; the report of the pilot stations, the coverage register, ADR-0025, the risk and licence registers, the design brief, the contributing guide, `AGENTS.md` and the registers. |
| Decisions     | D-0083 and D-0084 (approved by the Project Owner); D-0085 and D-0086 (adopted); ADR-0025 (accepted) ([`DECISIONS.md`](DECISIONS.md)).                                                                                                                                                                                                                                                                                                                                                                                                                          |

### Tests executed

| Gate                                               | Local run (macOS arm64, PostGIS under emulation, 2026-11-30)                                                                                                                          | GitHub Actions                               |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| Format, lint (3 import contracts kept), type-check | PASS                                                                                                                                                                                  | Checks of the pull request head              |
| Dependency licences                                | PASS: 690 packages, 2 waived, 0 violations; no new dependency                                                                                                                         | Checks of the pull request head              |
| Unit, property, contract, database tests           | PASS: 787 pytest with the database (coverage 98.7%), the plausibility check, the map gaps and their report at 100% with property tests; 141 Vitest (web coverage 99.6% of statements) | PostGIS service, mandatory                   |
| End-to-end and accessibility                       | PASS: 42/42 in desktop and mobile Chromium; a first run timed out waiting for its servers, the rerun started them in about a second                                                   | Checks of the pull request head              |
| Pilot stations                                     | 2934 walks measured against two distances and three bounds; the gaps of the eight maps reported in `docs/research/MAP_GAPS.md`                                                        | Not run: the layouts stay off the repository |
| Container stack                                    | PASS: through NGINX, Napoli Centrale 13 to 25 is withheld on the station page with its figures (3578 m, 177 m apart, limit 932 m); Roma Termini 1 to 2 stays a 32 m walk              | Container jobs of CI                         |

### Open problems

1. **Real walks withheld**: some of the 81 step-free walks withheld at Roma Termini, to its remote
   platforms, may be real; no distance alone tells them from a gap, and on-site checks are the
   remedy (R-20).
2. **Wrong walks within the bound**: a walk the map gets wrong but not absurdly long is still
   shown; the bound only catches the absurd ones.
3. **The gaps wait for the map**: Bologna Centrale (tracks 16 to 19 and the platform of track 2),
   Roma Termini (track 20bis) and Napoli Centrale need fixes in OpenStreetMap by its contributors
   and a fresh import, which needs a download approved by the Project Owner.
4. **Lifts in the shortest walk** and **what the steps cannot say** (walking time per step, levels,
   sectors, landmarks) are unchanged from Sprint 13.
5. **Carried over**: nothing deployed (D-0071); limits per process and per address (ADR-0019);
   fixable-only image scanning and Renovate not installed; the legal opinion of D-0025; English
   explanations of the API besides the problem types; no live source, platforms, formations or
   coach positions; walking speeds (R-21); manual data refresh (Trenord from 2026-12-13); decisions
   D-0025, D-0022, D-0003, D-0010, D-0015, D-0016.

### Review requested

- **Claude** — independent review of `git diff main...feat/s14-plausible-walks`, with priority on:
  the distance between platforms and its plane; the check of every pair and the walk bounds of the
  connections; the groups and missing pairs of the gaps; the wording of the implausible walk in
  Italian; the attribution of the report.
- **ChatGPT** — architectural supervision of ADR-0025 and of the bound (D-0084), and the choice for
  Sprint 15.
- **Project Owner** — approve Sprint 14 and choose the Sprint 15 option; the withheld walks can be
  tried in the local stack (Napoli Centrale, Roma Termini step-free).

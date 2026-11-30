# Handoff

Latest hand-over between contributors, following [`AGENTS.md`](../../AGENTS.md) §11. Earlier
handoffs remain available in the Git history of this file.

## Sprint 10 — ready for a private beta, without deploying (2026-11-30)

| Field         | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Context       | The Project Owner approved Sprint 9 on 2026-11-30 and chose option A (D-0066); pull request #9 was merged. During the sprint the Project Owner decided to deploy only once the application is complete, after its design (D-0071). Plan and report: [`SPRINT_10.md`](../product/sprints/SPRINT_10.md).                                                                                                                                                                                       |
| Objective     | Everything invited passengers would need short of spending money: a general limit of requests per client, container image scanning, a privacy page, no client address in any log, and the hosting options with their costs for a later decision.                                                                                                                                                                                                                                             |
| Branch        | `feat/s10-private-beta`, merged into `main` on 2026-11-30 through pull request [AlexTesta00/railspot#10](https://github.com/AlexTesta00/railspot/pull/10) (rebase and merge) after the Project Owner approved the sprint.                                                                                                                                                                                                                                                                    |
| Commit SHA    | Work baseline `d99a882`; this handoff and the sprint report are `7dc231a`, the head of `main` after the merge. All eight pull-request checks passed on the branch head.                                                                                                                                                                                                                                                                                                                      |
| Files changed | 42 files: the limiters, their dependency and errors in `apps/api` with unit, property and API tests; the regenerated contract and client; the limited state, the privacy page and its links in `apps/web` with unit and end-to-end tests; the NGINX main configuration and the web image; the image scan in the security workflow and a log check in the container smoke test; ADR-0019 to ADR-0021, the hosting study, the design brief, the threat model, `SECURITY.md` and the registers. |
| Decisions     | D-0066 and D-0071 (approved by the Project Owner); D-0067 to D-0070 (adopted); ADR-0019 and ADR-0020 (accepted); ADR-0021 (proposed, deferred) ([`DECISIONS.md`](DECISIONS.md)).                                                                                                                                                                                                                                                                                                             |

### Tests executed

| Gate                                                          | Local run (macOS arm64, PostGIS under emulation, 2026-11-30)                                                                                                                               | GitHub Actions                         |
| ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------- |
| Format, lint (3 import contracts kept), type-check, workflows | PASS, actionlint included                                                                                                                                                                  | Checks of the pull request head        |
| Dependency licences                                           | PASS: 493 packages, 2 waived, 0 violations; no new dependency                                                                                                                              | Checks of the pull request head        |
| Unit, property, contract, database tests                      | PASS: 719 pytest with the database (coverage 98.5%); 107 Vitest (web coverage 99.5% of statements)                                                                                         | PostGIS service, mandatory             |
| End-to-end and accessibility                                  | PASS: 26/26 in desktop and mobile Chromium, the privacy page included                                                                                                                      | Checks of the pull request head        |
| Container stack                                               | PASS: web server as uid 101 on NGINX 1.30.8; through NGINX, 61 answers then `429` with `Retry-After: 1`; no client address in the web server's logs                                        | Smoke test extended with the log check |
| Image scan (Grype 0.122.1)                                    | PASS: no high or critical vulnerability with a fix in either image; the API image lists medium, low and unknown ones (Python 3.15.2 advisories fixed only in 3.16, pending Debian updates) | New job in the security workflow       |

### Open problems

1. **Nothing is deployed** (D-0071): reports and feedback from passengers wait for the complete
   application; the hosting prices must be read again before the decision (ADR-0021).
2. **The design comes next**: the neutral style stays until the Project Owner approves the proposals
   of Claude Design; the brief in `docs/design/` is up to date.
3. **Limits are per process and per address** (ADR-0019): passengers behind one shared address share
   a limit, several processes multiply it; the values are revisited with real traffic.
4. **Image scanning gates only fixable vulnerabilities** of the images RailSpot builds: the others are
   listed, the database image is not scanned, and without Renovate base images are updated by hand.
5. **Notices to confirm**: the legal opinion of D-0025 is asked about anonymity and the privacy page,
   which names no controller (D-0015) and claims no compliance.
6. **Carried over**: no visual identity yet; English explanations of the API besides the problem
   types; no live source, platforms, formations or coach positions; walking speeds (R-21); map
   quality (R-20); manual data refresh (Trenord from 2026-12-13); decisions D-0025, D-0022, D-0003,
   D-0010, D-0015, D-0016; Renovate not installed.

### Review requested

- **Claude** — independent review of `git diff main...feat/s10-private-beta`, with priority on: the
  generic cell rate algorithm and the bounded client tables; that the limit runs before validation
  and never in a thread; that no client address reaches any log (NGINX configuration and error
  level); the web image as an unprivileged user on a read-only file system; the archives and the
  failure policy of the image scan; the statements of the privacy page against the code.
- **ChatGPT** — architectural supervision of ADR-0019 to ADR-0021, and the choice for Sprint 11.
- **Project Owner** — approve Sprint 10 and choose the Sprint 11 option; bring the design brief to
  Claude Design.

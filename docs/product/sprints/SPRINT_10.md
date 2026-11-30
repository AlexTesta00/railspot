# Sprint 10 — Ready for a private beta

- Start: 2026-11-30, after the Project Owner approved Sprint 9 and chose option A of its report
  (D-0066).
- Goal: everything RailSpot needs before invited passengers can use it, short of spending money:
  the hosting options with their costs for the Project Owner's decision; once a provider is
  approved, a staging environment deployed by a reviewed workflow; a general limit of requests per
  client; the container images scanned for known vulnerabilities; a privacy page that says what
  RailSpot processes.
- Why: the passenger observations of Sprint 9 wait for RailSpot to be reachable, and a service
  reachable by anyone needs protection from abuse and a plain statement of what it processes.
- Out of scope: accounts, which move to a later sprint with the other themes of the roadmap; a
  public launch; monitoring beyond the health checks; any live railway source.
- Branch: `feat/s10-private-beta`, merged into `main` through one pull request.
- Status: **completed and approved by the Project Owner on 2026-11-30**; merged into `main`
  through pull request [AlexTesta00/railspot#10](https://github.com/AlexTesta00/railspot/pull/10).
  The staging deployment was dropped when the Project Owner decided to deploy only once the
  application is complete, after its design (D-0071).

## Rules for this sprint

- No agent creates an account, buys a service, accepts terms or chooses a production secret: the
  Project Owner decides the provider and the costs, creates the account and sets the secrets.
- Prices are those of the providers' official pages on the day they were read, quoted as shown;
  a figure that is not on an official page is reported as not stated, never estimated.
- Nothing is deployed before the Project Owner approves a provider; the deployment runs only when
  the Project Owner starts it.
- The general limit treats client addresses as the limit of reports does (D-0061): in memory only,
  under a per-process secret, never stored or logged.
- The privacy page describes what RailSpot does today and claims no compliance; the controller is
  named only once the Project Owner designates one (D-0015, D-0025).
- No quality threshold is lowered; every scanner exception states its reason and its expiry.

## Tasks

### S10-C01 — Close the Sprint 9 handoff

- Commit: `docs(ai): record the sprint 9 approval and merge`.

### S10-C02 — Plan the sprint

- Objective: this document and decision D-0066.
- Commit: `docs(product): plan sprint 10 private beta readiness`.

### S10-C03 — Hosting options

- Objective: a comparison of hosting in the European Union for the API, the web server and
  PostgreSQL with PostGIS (virtual servers, platform services, the Italian regions of the large
  clouds) with the official prices, the regions, the work each option leaves to RailSpot and the
  privacy points; a proposed ADR and the Project Owner's decision.
- Commit: `docs(research): compare hosting options for the private beta`.

### S10-C04 — General rate limit

- Objective: a limit of requests per client over the whole API, a steady rate with a burst, kept in
  memory like the limit of reports; IPv6 clients counted per `/64` network, since a single device
  holds a whole network; memory bounded without a full scan when the table is full; a `429` with
  the problem type `urn:railspot:problem:too-many-requests` and `Retry-After`, which the web
  application explains in Italian.
- Commit: `feat(api): limit the requests of each client across the api`.

### S10-C05 — Container image scanning

- Objective: the API and web images scanned for known vulnerabilities on every pull request, on
  `main` and every week; the job fails on high or critical vulnerabilities that have a fix;
  exceptions carry a reason and an expiry date.
- Commit: `ci(security): scan the container images for known vulnerabilities`.

### S10-C06 — Privacy page

- Objective: a page in Italian, reachable from every page, that says what RailSpot processes now:
  no account, no cookie, no analytics, anonymous reports kept twelve months, client addresses used
  in memory only to limit requests, no address in the logs; and what is still undecided.
- Commit: `feat(web): add a privacy page`.

### S10-C07 — Staging deployment (dropped)

- Objective: after the Project Owner's decision, the deployment definition and the workflow for
  the chosen provider, started by hand behind a protected environment.
- Dropped on 2026-11-30: the Project Owner decided to deploy only once the application is complete,
  after its design (D-0071).

### S10-C08 — Report and handoff

- Objective: the ADRs, the threat model, the registers, this report, the handoff and the pull
  request.
- Commit: `docs(ai): add the sprint 10 report and handoff`.

## Plan and outcome

Commit references are those on `main` after the rebase merge.

| ID      | Task                       | Outcome                                                                                                                                                                           | Commits              |
| ------- | -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------- |
| S10-C01 | Close the Sprint 9 handoff | Approval, option A, merge and commit references on `main` recorded; the roadmap gave Sprint 10 to the private beta                                                                | `6ead9a9`            |
| S10-C02 | Plan the sprint            | This plan and decision D-0066                                                                                                                                                     | `20c3993`            |
| S10-C03 | Hosting options            | Official prices of ten providers with what each leaves to RailSpot, where data stay and which log client addresses; ADR-0021 proposed; the decision deferred by the Project Owner | `c6e1640`, `81296f2` |
| S10-C04 | General rate limit         | Bursts of 60 requests then 2 per second per client by the generic cell rate algorithm; IPv6 per `/64`; tables bounded without scans; `429` explained in Italian; ADR-0019         | `dcc4170`            |
| S10-C05 | Container image scanning   | Grype on pull requests, `main` and weekly, failing on high or critical vulnerabilities with a fix (ADR-0020); the web image rebuilt on NGINX 1.30.8 with no access log (D-0068)   | `daa91d1`, `7d12aae` |
| S10-C06 | Privacy page               | `/privacy`, linked from every page and from the report form: what RailSpot processes today and what is undecided, with no claim of compliance                                     | `1e6e6cf`            |
| S10-C07 | Staging deployment         | Dropped: deployment waits until the application is complete (D-0071)                                                                                                              | —                    |
| —       | Design brief               | The Sprint 10 screens and states for Claude Design                                                                                                                                | `d99a882`            |
| S10-C08 | Report and handoff         | Decisions D-0067 to D-0071, the threat model, the registers, this report, the handoff and the pull request                                                                        | the closing commits  |

### Deviations from the plan

- **No staging.** The Project Owner decided on 2026-11-30 to deploy only once the application is
  complete, and to design it first (D-0071); the hosting study stays as a proposal.
- **An unplanned privacy fix.** The NGINX of the web image wrote the address and user agent of every
  request to its output; it now keeps no access log and logs request errors only when critical, and
  the container smoke test checks it (D-0068).
- **A new base for the web image.** The first image scan found critical vulnerabilities in
  NGINX 1.30.6; the image now starts from the official NGINX 1.30.8 image, run as its unprivileged
  user, with zlib upgraded (D-0068).

## What the work showed

- **The web server logged every passenger.** The privacy rules held in the API, but the NGINX in
  front of it kept the access log of its base image since Sprint 0. Nothing was ever deployed, so
  only local and CI runs were affected; every component that sees requests needs the same check.
- **Lockfile scans miss the base images.** OSV-Scanner reads the lockfiles; the critical
  vulnerabilities were in NGINX and system libraries of the base image, which only an image scan
  sees.
- **Images move.** The unprivileged NGINX image moved to a new registry namespace; the pinned digest
  kept the build reproducible but stale. Renovate, not installed, would have proposed the update.
- **No platform hosts in Italy.** Italian locations come only with virtual servers and the large
  clouds; some platforms keep client connection data in their own logs, which matters for D-0061.

## Problems found and solved during the sprint

| Problem                                                                                 | Resolution                                                                                     |
| --------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| The unprivileged NGINX 1.30.8 image was republished on the day, younger than three days | The official NGINX 1.30.8 image, a week old, run as its unprivileged user with our own config  |
| Alpine shipped zlib 1.4 for a critical advisory that the base image did not include yet | `zlib>=1.4` upgraded in the image until the base includes it; the scan fails while it lacks it |
| OSV-Scanner has no filter for vulnerabilities with a fix when it scans images           | Grype for the images; OSV-Scanner stays for the lockfiles                                      |
| A synchronous FastAPI dependency would run the limiter in a thread pool                 | The dependency is asynchronous: the limiters stay on the event loop, without locks             |
| Rounding of floating-point instants could make a request that is on time wait           | A tolerance of one nanosecond in both limiters, checked by property tests                      |
| A full table of clients was scanned on each new client                                  | Clients kept in order of admission; idle ones leave from the front, one at a time              |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 11

The Project Owner asked to design the application before deploying it (D-0071). Two ways to do it:

| Option                              | Content                                                                                                                                                                                                                                                                                                                      |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A. Identity and design system first | With Claude Design, from the brief in `docs/design/`: identity proposals for the Project Owner's approval, design tokens, mock-ups with every state of the existing screens (stations, trains, connections, reports, privacy) and of the platform diagram; then the approved tokens and components replace the neutral style |
| B. Information architecture first   | Wireframes and flows of the whole product, including the screens that do not exist yet (where to wait for a coach, step-by-step walks, trip monitoring), agreed before any visual identity; the identity follows in the next sprint                                                                                          |

The Project Owner approved Sprint 10 and chose option A on 2026-11-30.

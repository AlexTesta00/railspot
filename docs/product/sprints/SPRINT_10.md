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
- Out of scope: accounts, which move to Sprint 11 with the later themes of the roadmap; a public
  launch; monitoring beyond the health checks; any live railway source.
- Branch: `feat/s10-private-beta`, merged into `main` through one pull request.
- Status: **in progress.**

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

### S10-C07 — Staging deployment

- Objective: after the Project Owner's decision, the deployment definition and the workflow for
  the chosen provider, started by hand behind a protected environment, with the procedure the
  Project Owner follows to create the account and the secrets; verified on staging once they exist.
- Commit: decided with the provider.

### S10-C08 — Report and handoff

- Objective: the ADRs, the threat model, the registers, this report, the handoff and the pull
  request.
- Commit: `docs(ai): add the sprint 10 report and handoff`.

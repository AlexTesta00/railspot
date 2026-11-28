# Sprint 1 — Data feasibility

- Start: 2026-11-28, after the Project Owner approved Sprint 0.
- Goal: establish which railway data RailSpot can lawfully obtain, in which form and under which
  terms, and lay down the data contracts and reference data the next sprints build on. **No live
  integration and no railway feature** are in scope.
- Branch: `feat/s01-data-feasibility`, merged into `main` through one pull request.
- Status: **in progress.**

## Rules for this sprint

- Only public, official documentation is consulted; no account is created, no CAPTCHA, login or
  rate limit is bypassed, no undocumented endpoint is called and nothing is scraped. Open services
  with a published usage policy (the public Overpass API) are used within that policy.
- Every fact recorded in the repository carries its source and the date it was consulted; what
  cannot be established is written down as unknown, together with the question to ask.
- Licence interpretations are an engineering assessment, not legal advice; the ones that matter
  for commercial use are flagged for review by a lawyer.

## Tasks

### S01-C01 — Close the Sprint 0 handoff

- Objective: the Sprint 0 record states what happened after the `0.0.1` tag.
- Files: `docs/ai/HANDOFF.md`, `docs/product/sprints/SPRINT_00.md`.
- Acceptance: rulesets and the verified Release run are recorded with links.
- Commit: `docs(ai): record the final sprint 0 publication state`.

### S01-C02 — Plan the sprint

- Objective: this document, plus the roadmap status.
- Files: `docs/product/sprints/SPRINT_01.md`, `docs/product/ROADMAP.md`.
- Commit: `docs(product): plan sprint 1 data feasibility`.

### S01-C03 — Data-source feasibility study

- Objective: one record per candidate source — RFI live boards, RFI ePIR / Network Statement, RFI
  and FS open data, ERA RINF, ViaggiaTreno, Trenitalia, Italo, Trenord, the Italian National Access
  Point (NeTEx, SIRI), GTFS / GTFS-Realtime feeds, OpenStreetMap, manufacturers and operators for
  rolling stock, passenger observations.
- Prerequisites: none.
- Files: `docs/research/DATA_SOURCES.md`.
- Implementation: parallel desk research on official documentation; synthesis by the coding agent,
  which re-checks the licence and commercial-reuse conclusions before recording them.
- Acceptance: every record states URL, owner, access type, formats, update frequency, coverage,
  authentication, rate limits, licence, commercial reuse, retention constraints, reliability,
  alternatives, the RailSpot needs it can serve, evidence and open questions.
- Tests: none (documentation); Prettier check.
- Commit: `docs(research): add the railway data source feasibility study`.

### S01-C04 — Licence register and dependency licence policy

- Objective: a register of dataset licences and their obligations, and an automated policy check
  for the licences of every JavaScript and Python dependency.
- Files: `docs/research/LICENSING.md`, `tools/railspot_tools/licenses.py`, its tests, CI step.
- Acceptance: the check fails on a disallowed or unknown licence that has no documented exception;
  the current dependency tree passes; the register lists obligations (attribution, share-alike,
  commercial restrictions) per dataset.
- Tests: unit tests for licence normalisation and policy decisions.
- Commits: `feat(tools): check dependency licences against an allow-list`,
  `docs(research): add the dataset licence register`.

### S01-C05 — Data contracts and validation

- Objective: JSON Schemas (Draft 2020-12) for provenance, data sources, stations, coverage and
  scenarios, and a validator that checks every data file against the schema it declares.
- Files: `data/schemas/`, `tools/` (new uv workspace member `railspot-tools`), tests.
- Acceptance: data files without `$schema`, with an unknown schema or with invalid content fail
  `pnpm test`; the schemas themselves are validated against the meta-schema.
- Tests: unit tests of the validator with valid and invalid documents.
- Commits: `chore(tools): add the railspot-tools workspace package`,
  `feat(data): add json schemas for reference data and fixtures`.

### S01-C06 — Data source registry

- Objective: a machine-readable registry of the sources studied in S01-C03, with access and
  authorization status, so that future adapters can be enabled only for authorized sources.
- Files: `data/reference/sources.json`.
- Acceptance: one entry per source of the study, valid against `data-source.schema.json`; no source
  is marked as authorized without a written authorization.
- Commit: `feat(data): add the data source registry`.

### S01-C07 — Pilot station catalogue

- Objective: the seven pilot stations with names, identifiers and coordinates, each field carrying
  its provenance.
- Files: `data/reference/stations.json`, `data/README.md` (licensing of third-party data).
- Implementation: identifiers and coordinates only from sources whose terms allow it (OpenStreetMap
  through one documented Overpass query, with ODbL attribution); anything else stays empty with a
  reason.
- Acceptance: valid against `station.schema.json`; no value without provenance.
- Commit: `feat(data): add the pilot station catalogue`.

### S01-C08 — Coverage register

- Objective: for each pilot station, the status of timetable, real-time, platform assignment,
  formation, platform geometry and station navigation coverage, kept separate as the brief requires.
- Files: `data/reference/coverage.json`.
- Acceptance: valid against `coverage.schema.json`; nothing is marked as covered before an
  authorized, integrated and validated source exists.
- Commit: `feat(data): add the coverage register`.

### S01-C09 — Simulated fixture for AS-001

- Objective: the Riccione → Milano Centrale → Brescia scenario as a machine-readable fixture marked
  as simulated, containing only the reported facts and explicit unknowns.
- Files: `data/fixtures/scenarios/as-001.json`.
- Acceptance: valid against `scenario.schema.json`; `nature` is `simulated`; no invented times,
  dates or formations.
- Commit: `test(data): add the simulated as-001 scenario fixture`.

### S01-C10 — Provider contract

- Objective: the behaviour every future data-source adapter must implement (authorization gate,
  disable switch, timeouts, retries with exponential backoff, circuit breaker, caching, rate-limit
  compliance, provenance mapping, staleness, graceful degradation) and an ADR for the data
  contracts.
- Files: `docs/architecture/PROVIDER_CONTRACT.md`, `docs/architecture/adr/0009-*.md`.
- Commit: `docs(architecture): define the provider contract and data contracts`.

### S01-C11 — Business track

- Objective: start customer discovery and risk management without inventing results.
- Files: `docs/business/CUSTOMER_DISCOVERY.md`, `docs/business/RISK_REGISTER.md`.
- Acceptance: hypotheses, interview plan and success criteria are labelled as such; risks have
  owner, likelihood, impact and mitigation.
- Commit: `docs(business): add the customer discovery plan and risk register`.

### S01-C12 — Data gate, report and handoff

- Objective: a go / no-go recommendation for Sprint 2 based on lawful, available data; the sprint
  report; the handoff; the pull request.
- Files: this document (report section), `docs/ai/HANDOFF.md`, `docs/ai/DECISIONS.md`.
- Acceptance: all quality gates green on the pull request; handoff complete.
- Commit: `docs(ai): add the sprint 1 report and handoff`.

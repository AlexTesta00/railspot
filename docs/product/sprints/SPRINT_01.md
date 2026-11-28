# Sprint 1 — Data feasibility

- Start: 2026-11-28, after the Project Owner approved Sprint 0.
- Goal: establish which railway data RailSpot can lawfully obtain, in which form and under which
  terms, and lay down the data contracts and reference data the next sprints build on. **No live
  integration and no railway feature** are in scope.
- Branch: `feat/s01-data-feasibility`, merged into `main` through one pull request.
- Status: **completed and approved by the Project Owner on 2026-11-28, together with the data
  gate**; merged into `main` through pull request
  [AlexTesta00/railspot#1](https://github.com/AlexTesta00/railspot/pull/1). Commit references
  are those on `main` after the rebase merge.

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

## Plan and outcome

| ID      | Task                                           | Outcome                                                                                       | Commits                                               |
| ------- | ---------------------------------------------- | --------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| S01-C01 | Close the Sprint 0 handoff                     | Rulesets and the verified Release run recorded                                                | `9ece318`                                             |
| S01-C02 | Plan the sprint                                | This plan; roadmap updated                                                                    | `bc39cc6`                                             |
| S01-C03 | Data-source feasibility study                  | 25 records, legal framework, questions by owner, recommendations                              | `990d5e6`                                             |
| S01-C04 | Licence register and dependency licence policy | Policy check in CI: 479 packages, 2 waivers, 0 violations; dataset licence register           | `e5bdc30`, `e708597`, `fee4113`                       |
| S01-C05 | Data contracts and validation                  | Six schemas; validator for schemas, documents, cross-file references and document links       | `ac94b59`, `9a08ec6`, `2733451`, `c018743`, `4ae75c2` |
| S01-C06 | Data source registry                           | 25 entries, all disabled: 6 need no authorization, 16 need one, 3 are internal or absent      | `6c21f06`                                             |
| S01-C07 | Pilot station catalogue                        | Seven stations, every value with provenance; the Rimini UIC code is marked as conflicting     | `ab2543e`                                             |
| S01-C08 | Coverage register                              | 42 station-dimension entries, all `candidate`: nothing is authorized, integrated or validated | `c918800`                                             |
| S01-C09 | Simulated fixture for AS-001                   | Only the reported facts, eight explicit unknowns, no invented date, time or formation         | `4e04e21`                                             |
| S01-C10 | Provider contract                              | Contract for future adapters and ADR-0009                                                     | `35512b1`                                             |
| S01-C11 | Business track                                 | Discovery plan (no fieldwork yet); risk register extended to R-17                             | `45317a5`, `5ab2c58`                                  |
| S01-C12 | Data gate, report and handoff                  | ADR-0010 (proposed), guides, this report, the handoff and the pull request                    | `fcd0c33`, `e1891b9` and the report commit            |

### Deviations from the plan

- The tooling commits use `chore(tools)` instead of `feat(tools)`: repository tooling is not a
  product feature and must not trigger a release. The workspace package was added together with the
  validator (`9a08ec6`) instead of in a commit of its own.
- The package uses the `src` layout: `tools/src/railspot_tools/`.
- Added during the sprint: the `validation` status of sourced values (`2733451`), the
  document-link check that keeps the registry consistent with the study (`c018743`), and the
  `public-download` access value, so that files without an open licence are not presented as open
  data.

## Data gate (S01-C12)

Evidence: [source study](../../research/DATA_SOURCES.md),
[licence register](../../research/LICENSING.md),
[coverage register](../../../data/reference/coverage.json).

| Dimension           | Lawful source today                                                     | Gate                                                  |
| ------------------- | ----------------------------------------------------------------------- | ----------------------------------------------------- |
| Station identity    | OpenStreetMap (ODbL), RINF identifiers with attribution                 | **Go**                                                |
| Timetable           | Regional CC BY feeds only (Trenord, Tuscany); national files unlicensed | **Go** for importers and tests; national data on hold |
| Platform geometry   | OpenStreetMap; RINF lengths and heights with reuse to confirm           | **Go** for development; RINF not shown to users       |
| Station navigation  | OpenStreetMap, unevenly mapped                                          | **Go** for modelling; surveys needed for guidance     |
| Real-time status    | None                                                                    | **No-go**                                             |
| Platform assignment | None                                                                    | **No-go**                                             |
| Train formation     | None                                                                    | **No-go**                                             |

**Recommendation: GO for Sprint 2** (railway domain, PostgreSQL/PostGIS, station and train-run
search) **with static data only; NO-GO** for real-time, platform-assignment and formation features,
and for showing RINF or National Access Point data to users, until written terms exist
([ADR-0010](../../architecture/adr/0010-data-source-strategy-for-the-pilot.md), proposed). The
regional timetables expire on 2026-12-12, so Sprint 2 importers must record validity from the start.

Decisions requested from the Project Owner:

1. Approve the data gate and ADR-0010 (D-0024).
2. Decide the data-acquisition track (D-0025): which organisations to contact, in what order, and
   whether to commission a legal opinion (a cost). The coding agent can draft the requests; nothing
   has been sent.
3. Consider whether RailSpot should become, or partner with, a ticket vendor or tour operator, the
   recipients of real-time data under Regulation (EU) 2021/782 Art. 10.
4. Approve the dependency licence policy and its two waivers (D-0022).
5. Still open from Sprint 0: D-0003, D-0010, D-0015, D-0016, and the Renovate installation.

## Problems found and solved during the sprint

| Problem                                                                          | Resolution                                                                     |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| mypy had no type information for `jsonschema`                                    | `types-jsonschema` pinned in the development group                             |
| The `referencing` retrieval hook did not type-check under mypy strict            | Schemas registered up front with `with_resources`, keyed by file URI           |
| EUR-Lex served empty pages to automated clients                                  | Official texts read from the EU Publications Office (Cellar)                   |
| `data-interop.era.europa.eu`, cited by RFI, no longer resolves                   | RINF queried through the ERA knowledge-graph endpoint                          |
| Several terms pages refused automated access (HTTP 403)                          | Excerpts labelled as such; one browser reading per page disclosed in the study |
| The Rimini `uic_ref` in OpenStreetMap disagrees with the RINF identifier pattern | Recorded as `conflicting`, with the explanation, never as fact                 |
| National Access Point files would have been labelled as open data                | New `public-download` access value                                             |
| Shipping real reference files left a validator branch untested (99% coverage)    | Dedicated test; Python coverage back to 100%                                   |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 2 — railway domain (not started)

| ID      | Task                                                                                                                                                           |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| S02-C01 | Domain model (pure Python): stations, operational points, platform edges, train runs identified by operator, number and service date, provenance value objects |
| S02-C02 | PostgreSQL and PostGIS in Compose and CI, pinned by digest; `GET /ready` checks the database (D-0011, D-0012)                                                  |
| S02-C03 | Persistence with SQLAlchemy and reversible Alembic migrations, through an ADR                                                                                  |
| S02-C04 | Importers from `data/reference/` into the database, keeping provenance and validity                                                                            |
| S02-C05 | Importer for the CC BY regional GTFS feeds, tested on a small attributed or synthetic fixture; expired data refused                                            |
| S02-C06 | `GET /api/v1/stations`, `GET /api/v1/stations/{id}` and `GET /api/v1/coverage`, with provenance; contract and client regenerated                               |
| S02-C07 | Import-contract check of the module boundaries in CI                                                                                                           |
| S02-C08 | Integration tests against PostgreSQL/PostGIS; property-based tests for time zones and service dates                                                            |
| S02-C09 | Report and handoff                                                                                                                                             |

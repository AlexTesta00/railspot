# ADR-0009: Data contracts, provenance and reference data

- Status: Accepted (reversible; adopted by the coding agent and documented)
- Date: 2026-11-28

## Context

The brief requires every railway datum to keep its source, acquisition and observation times,
validity, status (scheduled, observed, inferred) and uncertainty, and forbids presenting simulated
or stale data as real. Sprint 1 produces the first curated data — a source registry, the pilot
station catalogue, a coverage register and the AS-001 fixture — before any database exists
(Sprint 2), and these contracts will be shared by the API, the web and mobile clients and future
partners.

## Decision

- **Language-neutral contracts**: JSON Schema 2020-12 documents in `data/schemas/`, identified by
  their path and linked with relative `$ref` values so that editors and any language can use them.
- **Provenance everywhere**: every railway value uses the _sourced_ shape — a value with its
  provenance, or `null` with the reason it is unknown. There is no third option.
- **Three kinds of data**: curated reference data with provenance (`data/reference/`), test and
  scenario fixtures labelled `simulated`, `historical` or `synthetic` (`data/fixtures/`), and the
  schemas. Nothing in `data/` is live data.
- **The source registry gates adapters**: a source can be `enabled` only with an authorization
  status of `not-required` or `obtained`, enforced by the schema and by the
  [provider contract](../PROVIDER_CONTRACT.md).
- **One coverage register**: coverage claims (in the product, in marketing, in a future
  `GET /api/v1/coverage`) come only from `data/reference/coverage.json`, per station and per
  dimension.
- **Validation in CI**: `railspot-tools` validates the schemas against the meta-schema, every
  document against its schema, and the cross-file references; it runs inside the pytest suite.
- **Third-party data keeps its licence**: files containing third-party values carry the required
  attribution, and the licence register records each source's obligations.

## Consequences

- Reference data enters the Sprint 2 database through importers that read these files, so the
  files remain the reviewed source of truth for curated data.
- Domain models (Sprint 2) must map one to one onto these contracts; if Pydantic models later
  become the source of truth, the schemas will be generated from them with a drift test, as for
  OpenAPI.
- JSON Schema cannot express every rule (for example `valid_until` after `valid_from`); such rules
  belong to the domain code and to the validator's cross-file checks.

## Alternatives considered

- Pydantic models as the only contract: Python-specific, while clients and partners need a neutral
  format; remains possible later with generated schemas.
- YAML files: more ambiguity (implicit types) for no benefit with machine-written data.
- Loading data straight into a database: no database exists yet, and reviewable files are easier
  to audit for provenance and licences.

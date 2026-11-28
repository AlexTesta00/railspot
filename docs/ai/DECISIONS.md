# Decision log

Short register of decisions. Significant ones link to an ADR in
[`docs/architecture/adr/`](../architecture/adr/). Decisions approved by the Project Owner (PO)
prevail over agent proposals.

Status values: **Approved** (by the PO, including requirements set in the master development
brief), **Adopted** (reversible, low-risk, taken by an agent and documented), **Proposed**
(awaiting PO decision).

| ID     | Date       | Decision                                                                                                                                  | Status   | Reference                                                                     |
| ------ | ---------- | ----------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----------------------------------------------------------------------------- |
| D-0001 | 2026-11-28 | Modular monolith, API-first, in a pnpm + uv monorepo; no microservices.                                                                   | Approved | [ADR-0002](../architecture/adr/0002-modular-monolith-in-a-monorepo.md)        |
| D-0002 | 2026-11-28 | Runtime baseline: Node.js 26 LTS, Python 3.15, TypeScript 6.0 (not 7), pnpm 12, uv 0.13.                                                  | Adopted  | [ADR-0003](../architecture/adr/0003-runtime-and-toolchain-baseline.md)        |
| D-0003 | 2026-11-28 | Repository documentation is written in English (like code and commits); the user interface is Italian through i18n.                       | Proposed | —                                                                             |
| D-0004 | 2026-11-28 | The API owns the OpenAPI contract (`apps/api/openapi.json`); the TypeScript client is generated with `@hey-api/openapi-ts`.               | Adopted  | [ADR-0004](../architecture/adr/0004-openapi-contract-and-generated-client.md) |
| D-0005 | 2026-11-28 | `exactOptionalPropertyTypes` stays disabled: the generated client does not compile with it; `strict` and the other extra checks stay on.  | Adopted  | ADR-0004                                                                      |
| D-0006 | 2026-11-28 | Git tags without `v` are the only version source; manifests keep placeholder versions; first tag `0.0.1` created by hand.                 | Approved | [ADR-0005](../architecture/adr/0005-versioning-and-release-process.md)        |
| D-0007 | 2026-11-28 | Weekly release window on Sunday at 18:17 Europe/Rome, manual dispatch for hotfixes.                                                       | Approved | ADR-0005                                                                      |
| D-0008 | 2026-11-28 | macOS and Windows checks run before every release and on demand, not on every push, to control the cost of private-repository minutes.    | Proposed | [ADR-0006](../architecture/adr/0006-ci-and-quality-gates.md)                  |
| D-0009 | 2026-11-28 | 3-day minimum release age for every dependency (pnpm, uv, Renovate), pnpm trust policy `no-downgrade`, install scripts denied by default. | Adopted  | [ADR-0007](../architecture/adr/0007-dependency-and-supply-chain-policy.md)    |
| D-0010 | 2026-11-28 | Time-boxed exceptions (until 2027-01-31) for two advisories reachable only through `@vue/test-utils` development tooling.                 | Proposed | ADR-0007, `osv-scanner.toml`                                                  |
| D-0011 | 2026-11-28 | `GET /ready` is deferred until the API has a dependency to check (database, Sprint 2): today it would duplicate `/health`.                | Adopted  | —                                                                             |
| D-0012 | 2026-11-28 | PostgreSQL/PostGIS enter `compose.yaml`, CI and the code in Sprint 2 together with the first entities, not before.                        | Adopted  | [Roadmap](../product/ROADMAP.md)                                              |
| D-0013 | 2026-11-28 | The uvicorn access log is suppressed because it records client IP addresses; a privacy-reviewed request logger will replace it.           | Adopted  | [Threat model](../security/THREAT_MODEL.md)                                   |
| D-0014 | 2026-11-28 | Pull requests merge with rebase and merge only (linear history).                                                                          | Approved | [CONTRIBUTING](../../CONTRIBUTING.md)                                         |
| D-0015 | 2026-11-28 | Licensing placeholders (`UNLICENSED`, `LicenseRef-Proprietary`) until the PO defines the legal owner and the licence.                     | Proposed | —                                                                             |
| D-0016 | 2026-11-28 | The master development brief is not stored verbatim in the repository; its rules are distilled into `AGENTS.md` and `docs/product/`.      | Proposed | —                                                                             |

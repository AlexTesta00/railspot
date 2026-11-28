# Sprint 0 — Engineering foundation

- Date: 2026-11-28
- Goal: a clean, reproducible, documented, buildable and tested repository, ready to host RailSpot
  development, released as `0.0.1`.
- Status: **completed — awaiting Project Owner approval before Sprint 1.**

## Plan and outcome

| ID      | Task                                          | Acceptance criteria                                                                 | Commits                                                                                                                                                                      |
| ------- | --------------------------------------------- | ----------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| S00-C01 | Inspect the environment and existing work     | Folder, Git state, remotes and prototype checked; nothing overwritten               | —                                                                                                                                                                            |
| S00-C02 | Verify stable runtime and dependency versions | Compatibility matrix with official sources                                          | `e84de3f`                                                                                                                                                                    |
| S00-C03 | Monorepo workspace skeleton                   | pnpm workspace, pinned Node.js and pnpm, editor and line-ending rules               | `7c8aa06`                                                                                                                                                                    |
| S00-C04 | Enforce Conventional Commits                  | commitlint with scope allow-list, commit-msg hook rejects invalid messages          | `d653451`                                                                                                                                                                    |
| S00-C05 | Formatting                                    | Prettier, `format`/`format:check`, check-only pre-commit hook                       | `f4eb2c9`                                                                                                                                                                    |
| S00-C06 | Python toolchain and FastAPI skeleton         | uv workspace, Ruff (all rules), mypy strict, pytest strict, `/health`, 80% gate     | `aa4fbbb`                                                                                                                                                                    |
| S00-C07 | Structured logging                            | JSON lines, no personal data (access log suppressed)                                | `57f2e2e`, `bdf419d`                                                                                                                                                         |
| S00-C08 | OpenAPI contract                              | Committed `apps/api/openapi.json`, drift test                                       | `0e3990e`                                                                                                                                                                    |
| S00-C09 | Vue web application                           | TypeScript strict, router with page titles, i18n (Italian), Vitest, 75% gate        | `5fa17e5`                                                                                                                                                                    |
| S00-C10 | ESLint                                        | Type-aware strict and stylistic rules, pre-commit hook                              | `57810b6`                                                                                                                                                                    |
| S00-C11 | Generated TypeScript client                   | `@hey-api/openapi-ts` output committed, drift test                                  | `b286a94`                                                                                                                                                                    |
| S00-C12 | Web ↔ API integration                         | Service status through the generated client, timeout, error states                  | `0c0a014`                                                                                                                                                                    |
| S00-C13 | End-to-end tests                              | Playwright desktop and mobile Chromium, axe WCAG 2.2 A/AA, offline API case         | `13dd5a1`                                                                                                                                                                    |
| S00-C14 | Container images and Compose                  | Non-root, read-only, digests pinned, production smoke test                          | `3687103`                                                                                                                                                                    |
| S00-C15 | Renovate                                      | `config:best-practices` policy, validated in strict mode                            | `2111a75`                                                                                                                                                                    |
| S00-C16 | Continuous integration                        | All gates, SHA-pinned actions, least privilege, macOS and Windows                   | `852ecf5`, `abc76d5`                                                                                                                                                         |
| S00-C17 | Security scanning                             | gitleaks and OSV-Scanner; known advisories fixed or time-boxed                      | `7dede6b`, `a05673f`                                                                                                                                                         |
| S00-C18 | Semantic release                              | Weekly window, `${version}` tags, no package publication                            | `b0b3682`                                                                                                                                                                    |
| S00-C19 | Aggregated check command                      | `pnpm check` fails on the first problem                                             | `d53078e`                                                                                                                                                                    |
| S00-C20 | Governance and architecture documentation     | AGENTS/CLAUDE, ai/, ADRs, product, design, security, README, CONTRIBUTING           | `a033686` … `c0697ed`                                                                                                                                                        |
| S00-C21 | Publication                                   | Remote repository, settings, CI green on GitHub                                     | Repository public, settings, [CI](https://github.com/AlexTesta00/railspot/actions/runs/46191300522) green                                                                    |
| S00-C22 | Tag 0.0.1 and GitHub Release                  | Annotated tag on the validated main commit; release; recognised by semantic-release | Tag `0.0.1` → `21e985e`, [release](https://github.com/AlexTesta00/railspot/releases/tag/0.0.1), [verified](https://github.com/AlexTesta00/railspot/actions/runs/46191519627) |
| S00-C23 | Report and handoff                            | This report and [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md)                         | this commit                                                                                                                                                                  |

## Findings at the start (S00-C01)

- The working folder was empty and not a Git repository; no RailSpot prototype (v0.1) was found in
  the usual folders of the machine or among the owner's GitHub repositories, so the implementation
  started from scratch.
- Available: Git 2.56 with GPG commit signing, GitHub CLI (authenticated), Homebrew, Node.js 22 and
  24 through nvm, Python 3.15.2 (python.org installer without configured CA certificates), Docker
  Desktop (daemon stopped). Installed for the project: Node.js 26.13.1 (nvm, default unchanged),
  pnpm 12.23.0 for it, uv 0.13.10 (Homebrew), the Playwright Chromium headless shell. Docker Desktop
  was started to verify the images.

## Problems found and solved during the sprint

| Problem                                                                                  | Resolution                                                                     |
| ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| TypeScript 7 lacks the JavaScript API used by vue-tsc and typescript-eslint              | TypeScript 6.0.3, held below 7 by Renovate (ADR-0003)                          |
| Starlette 1.10 deprecates `httpx` in its test client (warnings are errors)               | `httpx2`                                                                       |
| FastAPI 0.165 keeps included routers unflattened                                         | Operation identifiers tested through the OpenAPI document instead of internals |
| vue-i18n 11 deprecates the `legacy` option; Vitest externalized the flag-dependent build | Compile-time flag only, vue-i18n transformed by Vite in tests, guard test      |
| Generated client does not compile with `exactOptionalPropertyTypes`                      | Flag disabled, other strict checks kept (ADR-0004)                             |
| `actionlint-py` downloads binaries at build time                                         | Official actionlint container image pinned by digest                           |
| **Access log leaked client IP addresses** despite `--no-access-log` (smoke test)         | Logger suppressed at configuration level, regression test (`bdf419d`)          |
| Five advisories in development tooling (OSV-Scanner)                                     | js-yaml override to the compatible fix; two time-boxed exceptions (ADR-0007)   |
| Renovate preset ignored `**/tests/**`, hence the end-to-end package                      | `ignorePaths` overridden                                                       |
| Local port 8080 taken by another service                                                 | Host ports configurable in Compose                                             |
| GitHub Actions jobs refused on the private repository (account billing state)            | Repository made public by the Project Owner (ADR-0008)                         |

## Report

The tables below are completed in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md), which records the
quality-gate results, the repository state, the release and the open problems at hand-over time.

### Proposed Sprint 1 — data feasibility (not started)

| ID      | Task                                                                                                                                                                                                                                                                                                                                                                                   |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| S01-C01 | Source study: RFI Monitor Live, RFI ePIR, ViaggiaTreno, the Italian National Access Point (NeTEx, SIRI), GTFS / GTFS-Realtime, OpenStreetMap, operator datasets, manufacturer documentation, passenger observations — URL, owner, access, format, update frequency, coverage, authentication, rate limits, licence, commercial reuse, retention constraints, reliability, alternatives |
| S01-C02 | Legal and licensing register for datasets and dependencies (`docs/research/`, `docs/security/`)                                                                                                                                                                                                                                                                                        |
| S01-C03 | Initial station catalogue for the seven pilot stations, with provenance and validation status                                                                                                                                                                                                                                                                                          |
| S01-C04 | Provider contracts (ports) and data schemas in `data/schemas/`, without live integration                                                                                                                                                                                                                                                                                               |
| S01-C05 | Reproducible fixtures in `data/fixtures/`, including AS-001 marked as simulated                                                                                                                                                                                                                                                                                                        |
| S01-C06 | Coverage register separating timetable, formation, platform and navigation coverage                                                                                                                                                                                                                                                                                                    |
| S01-C07 | Start of the business track: customer-discovery plan and risk register in `docs/business/`                                                                                                                                                                                                                                                                                             |
| S01-C08 | Data gate: go / no-go recommendation for Sprint 2 based on lawful, available data                                                                                                                                                                                                                                                                                                      |

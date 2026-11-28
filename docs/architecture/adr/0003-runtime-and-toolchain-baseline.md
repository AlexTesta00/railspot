# ADR-0003: Runtime and toolchain baseline

- Status: Accepted (reversible; adopted by the coding agent and documented)
- Date: 2026-11-28

## Context

The brief asks for LTS runtimes where available, stable versions compatible with the adopted
dependencies, no pre-releases and no floating versions. Versions were verified on 2026-11-28; the
full table and the sources are in the [compatibility matrix](../COMPATIBILITY_MATRIX.md).

## Decision

- **Node.js 26 (Active LTS)**, pinned to an exact version in `.nvmrc` and enforced by `engines`
  with `engineStrict`. pnpm 12 is pinned with its integrity hash in `packageManager`.
- **Python 3.15**, pinned to an exact patch in `.python-version`, `requires-python = "==3.15.*"`.
  uv 0.13 manages the workspace and the single `uv.lock`.
- **TypeScript 6.0**, not 7.0. TypeScript 7 (the native compiler) does not ship the JavaScript API
  that vue-tsc and typescript-eslint rely on, and typescript-eslint 8.74 only accepts TypeScript
  versions below 6.1. Renovate holds TypeScript below 7 until both tools support it.
- Strictness: mypy `strict` with extra error codes; TypeScript `strict` plus
  `noUncheckedIndexedAccess`, `noImplicitOverride`, `noImplicitReturns`, `noFallthroughCasesInSwitch`,
  `noUnusedLocals`, `noUnusedParameters`. `exactOptionalPropertyTypes` is off because the generated
  API client does not compile with it ([ADR-0004](0004-openapi-contract-and-generated-client.md)).
- Ruff enables every rule with a short, justified list of exceptions; with the Python 3.15 target
  it recommends PEP 810 `lazy` imports for annotation-only imports, which are adopted.
- Testing: pytest 9 in strict mode with warnings as errors; Vitest 5 with jsdom; Playwright with
  Chromium. Starlette's test client uses `httpx2`, which Starlette 1.10 requires.

## Consequences

- Local machines need Node.js 26.13.1 (`nvm use`) and uv; CI installs the same versions.
- Newest stable lines mean occasional ecosystem surprises (deprecations surfaced during Sprint 0
  were fixed, not suppressed). Python 3.14 remains a fallback if a planned dependency lags.
- Runtime upgrades are grouped by Renovate across `.nvmrc`, `.python-version` and container images,
  and new Python minor lines need explicit approval.

## Alternatives considered

- Node.js 24 (maintenance LTS since 2026-10-20): shorter support window, and semantic-release 26
  requires Node.js ≥ 26.13.
- Python 3.14: more mature, but all planned dependencies already support 3.15, which is supported
  one year longer.
- TypeScript 7: faster compiler, incompatible with the Vue and ESLint tooling today.

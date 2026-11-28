# ADR-0004: OpenAPI contract and generated TypeScript client

- Status: Accepted (reversible; adopted by the coding agent and documented)
- Date: 2026-11-28

## Context

The REST API is the contract between the backend, the web application, a future mobile application
and partner integrations. The brief requires OpenAPI, a generated TypeScript client and contract
compatibility tests.

## Decision

- **The API owns the contract.** FastAPI renders the OpenAPI 3.1 document, committed as
  `apps/api/openapi.json`. Operation identifiers are the endpoint function names, so generated
  method names stay stable. The document version is the contract label `v1`; the build version is
  reported by `/health`.
- **Drift is a test failure.** A pytest contract test compares the committed document with the
  application; a Vitest test regenerates the client into a temporary directory and compares it file
  by file with `packages/api-client/src/generated/`. `pnpm api:generate` refreshes both.
- **Generator: `@hey-api/openapi-ts`** with the fetch client, types and SDK plugins. The generated
  code has no runtime dependency, is committed (reviewable in pull requests) and is excluded from
  Prettier and ESLint, but type-checked in strict mode.
- The web application only talks to the API through this client.

## Consequences

- Any API change that is not regenerated fails CI before review.
- The generated code does not compile with `exactOptionalPropertyTypes`, so that flag is disabled
  across the TypeScript configurations.
- `@hey-api/openapi-ts` is pre-1.0: updates can be breaking and are reviewed individually. One of
  its transitive dependencies (js-yaml) needed a security override
  ([ADR-0007](0007-dependency-and-supply-chain-policy.md)).
- Breaking-change detection between a pull request and main (for example `oasdiff`) will be added
  with the first `/api/v1` resource.

## Alternatives considered

- **openapi-typescript + openapi-fetch**: smaller output, but openapi-typescript 7.13 declares
  `typescript ^5.x`, has open TypeScript 6 compatibility issues and pull requests, and had no
  functional change for nine months.
- **Contract-first (hand-written OpenAPI, generated server stubs)**: more ceremony with a single
  backend team; can be revisited for public partner APIs.
- **Generating the client at install or build time instead of committing it**: hides client
  changes from review and makes installs depend on generation.

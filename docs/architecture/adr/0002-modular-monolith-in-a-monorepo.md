# ADR-0002: API-first modular monolith in a monorepo

- Status: Accepted (approved in the master development brief)
- Date: 2026-11-28

## Context

RailSpot needs a web application now, a mobile application and partner APIs later, and a
prediction engine whose quality is the product's core value. The team is small, the domain is still
being discovered, and infrastructure costs must stay sustainable.

## Decision

- One Git repository containing a pnpm workspace (`apps/web`, `packages/*`, `tests/e2e`) and a uv
  workspace (`apps/api`), with one authoritative lockfile per ecosystem.
- One deployable backend (FastAPI) organised in modules with explicit boundaries (see
  [`../OVERVIEW.md`](../OVERVIEW.md)). Business logic lives in the backend; clients consume the
  versioned REST API (`/api/v1`) described by OpenAPI.
- No microservices until a concrete, documented need (scaling profile, team boundaries, isolation)
  justifies one, through a new ADR.

## Consequences

- One pull request can change the API, the contract, the generated client and the web app
  atomically, with one CI run proving they agree.
- Module boundaries must be enforced by review and, from Sprint 2, by an automated import contract;
  otherwise a monolith decays into a tangle.
- Shared tooling configuration lives at the root, which keeps commands uniform (`pnpm check`).

## Alternatives considered

- **Microservices from day one**: distributed failure modes, deployment and observability costs
  with no current benefit.
- **Separate repositories** for API, web and client: contract drift between repositories and
  coordinated releases for every change.
- **Backend-for-frontend logic in the web app**: would block the mobile app and partner APIs from
  reusing it.

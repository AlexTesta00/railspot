# Architecture overview

RailSpot starts as an **API-first modular monolith** in a monorepo
([ADR-0002](adr/0002-modular-monolith-in-a-monorepo.md)). Every component can later be extracted
into its own service, but no distributed-system complexity is paid for until a measured need
exists.

## Components today (Sprint 9)

```text
                       ┌──────────────────────────────────────────────┐
  Browser ──HTTPS──►   │ web container: NGINX (unprivileged)          │
  (Vue SPA)            │  • static Vue build, strict CSP              │
                       │  • /health, /api/* ──► api:8000 (same origin)│
                       └───────────────┬──────────────────────────────┘
                                       │
                       ┌───────────────▼──────────────────────────────┐
                       │ api container: uvicorn + FastAPI             │
                       │  /health, /ready, /api/v1 (stations,         │
                       │  coverage, train runs, rolling stock,        │
                       │  coach positions, station platforms and      │
                       │  walks, connections, live feeds; POST of     │
                       │  anonymous passenger observations)           │
                       │  live-feed pollers ──HTTPS──► live sources   │
                       │  (none configured: no source is authorized)  │
                       └───────────────┬──────────────────────────────┘
                                       │ asyncpg
                       ┌───────────────▼──────────────────────────────┐
                       │ db container: PostgreSQL 18 + PostGIS 3.7    │
                       └───────────────▲──────────────────────────────┘
                                       │ migrations, reference import
                       migrate job (railspot-api CLI, runs before the API)

  apps/api ──renders──► apps/api/openapi.json ──generates──► packages/api-client ──► apps/web
```

| Component               | Technology                                                    | Notes                                                                                                                                               |
| ----------------------- | ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `apps/api`              | Python 3.15, FastAPI, Pydantic, uvicorn                       | Application factory, no import side effects; `railspot-api` CLI for migrations and imports                                                          |
| Database                | PostgreSQL 18, PostGIS 3.7, SQLAlchemy Core, asyncpg, Alembic | Hand-written reversible migrations ([ADR-0011](adr/0011-persistence-stack.md))                                                                      |
| `apps/api/openapi.json` | OpenAPI 3.1                                                   | Contract owned by the API ([ADR-0004](adr/0004-openapi-contract-and-generated-client.md), [ADR-0012](adr/0012-api-conventions-for-railway-data.md)) |
| `packages/api-client`   | `@hey-api/openapi-ts` (fetch client, types, SDK)              | Generated, no runtime dependency                                                                                                                    |
| `apps/web`              | Vue 3, TypeScript, Vite, Vue Router, vue-i18n                 | Italian passenger flows (stations, train runs, connections) on a neutral provisional style; calls through the generated client with time limits     |
| `tests/e2e`             | Playwright, axe-core                                          | Real API + production web build                                                                                                                     |
| `infra/docker`          | Multi-stage images, NGINX, PostGIS                            | Read-only, non-root, digests pinned                                                                                                                 |

Data contracts and curated data live outside the services, in `data/`: JSON Schemas, the source
registry, the pilot station catalogue, the rolling-stock catalogue, the coverage register and
fixtures (including synthetic formations), validated in CI by the `railspot-tools` workspace member
([ADR-0009](adr/0009-data-contracts-and-reference-data.md)). The
API image ships the reference data of its release, and `railspot-api import-reference` loads them;
`railspot-api import-gtfs` loads the timetable of an enabled source from a file a person
downloaded, and `railspot-api import-osm` the OpenStreetMap layout of a station, kept in a separate
layer ([ADR-0015](adr/0015-station-layer-from-openstreetmap.md)). Live feeds are polled in the
background by adapters that follow the [provider contract](PROVIDER_CONTRACT.md), only while the
registry enables their source; none is configured ([ADR-0017](adr/0017-live-data-layer.md)). The
use cases
apply a display policy: a value whose source is not authorized for display reaches clients as an
unknown that names the source ([ADR-0012](adr/0012-api-conventions-for-railway-data.md)). Every
resource under `/api/v1` is limited per client, in memory only
([ADR-0019](adr/0019-limits-of-requests-per-client.md)).

Not present yet, by design: a shared cache, authentication, billing. Each arrives in the sprint
that needs it ([roadmap](../product/ROADMAP.md)); live sources wait for an authorization
([ADR-0010](adr/0010-data-source-strategy-for-the-pilot.md)), and their only background jobs are
the live-feed pollers, which keep the last valid feed in memory, and the deletion of passenger
reports whose twelve months have passed ([ADR-0018](adr/0018-passenger-observations.md)).

## Module boundaries

The API package is organised in layers, with one dependency rule:

```text
http (FastAPI routers) ──► application (use cases) ──► domain (railway model, pure Python)
                                   │                          ▲
                                   ▼                          │
                 infrastructure (PostgreSQL/PostGIS, providers, cache) implements ports
```

- **Domain** (`railway`, `prediction`, `navigation`, `transfer` modules): pure Python and, for the
  prediction engine, NumPy/SciPy. It imports nothing from FastAPI, SQLAlchemy or provider clients,
  so it is testable without a database, a frontend or network access. Units are SI; time is UTC
  internally with explicit `Europe/Rome` service dates. Train geometry is one-dimensional, in
  metres from the front of the train ([ADR-0013](adr/0013-geometric-model-of-trains.md)); the
  geometric engine places it along a platform with interval uncertainty
  ([ADR-0014](adr/0014-placement-along-a-platform.md), [validation note](GEOMETRIC_ENGINE.md)),
  and connections are assessed with walking times and margins as intervals
  ([ADR-0016](adr/0016-connections-and-walking-speeds.md)) on the expected times of fresh live
  updates where they exist; live updates follow the propagation rules of GTFS-Realtime and have
  a freshness ([ADR-0017](adr/0017-live-data-layer.md)).
- **Application**: use cases that orchestrate the domain through ports (interfaces) and return
  results carrying provenance, freshness and uncertainty.
- **Infrastructure**: adapters for persistence, each railway data source (one adapter per
  authorized source, individually switchable off), caching and external services.
- **HTTP**: request validation, versioned resources under `/api/v1`, structured errors.

Entry points (`main`, `cli`) sit on top and wire the layers together. `pnpm lint` enforces the rule
with import-linter (`[tool.importlinter]` in `pyproject.toml`): HTTP and infrastructure never import
each other, the application imports neither, the domain imports none of the others, and neither
the domain nor the application imports a web framework, an ORM or a driver. If the prediction
engine needs independent versioning or reuse outside the API, it moves to its own workspace package
under `packages/` through an ADR.

Authentication, subscriptions and entitlements will be separate modules with the backend as the
only authority for entitlements; billing integrates an established provider (Stripe is to be
evaluated), never custom payment processing.

## Contracts and clients

- The OpenAPI document is rendered from the FastAPI application and committed. A contract test
  fails when it drifts; a second test regenerates the TypeScript client and compares it file by
  file.
- Inside `/api/v1` changes must be backward compatible. Breaking-change detection between the base
  branch and a pull request (for example with `oasdiff`) will be added with the first `/api/v1`
  resource.
- A future mobile application (`apps/mobile/`) reuses the API, the contract, the generated clients
  and the design tokens, not DOM components.

## Cross-cutting concerns

- **Configuration**: environment variables with the `RAILSPOT_` prefix, validated at start-up
  ([`.env.example`](../../.env.example)).
- **Logging**: one JSON object per line on stdout; no personal data, no access log.
- **Observability**: OpenTelemetry is introduced progressively once there are real request paths
  worth tracing.
- **Security headers**: set by NGINX (CSP, `nosniff`, referrer and permissions policies); HSTS by
  the TLS terminator of the future hosting platform.
- **Versioning**: Git tags, released by semantic-release
  ([ADR-0005](adr/0005-versioning-and-release-process.md)).

## Deployment

The hosting target is not chosen yet. `compose.yaml` runs the production images locally and in CI
as a smoke test; staging and production workflows, environments, rollback and database migration
compatibility will be defined in a dedicated ADR before the first deployment.

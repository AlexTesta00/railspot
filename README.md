# RailSpot

Predictive railway navigation for passengers: where your coach will stop, where to wait on the
platform, which door to use and how to reach your connection in time — with honest uncertainty and
visible data provenance.

> **Status — Sprint 9, passenger observations.** The API serves station search, the coverage register,
> scheduled train runs from openly licensed regional timetables, a rolling-stock catalogue, coach
> positions at a stop, the platforms and walks of the eight pilot stations from OpenStreetMap, and
> the connections after an arrival with walking times and margins as ranges, never a guarantee. A
> live-data layer (GTFS-Realtime trip updates, polled under the provider contract, with freshness
> states) is built and tested on synthetic feeds only. The web application, in Italian and on a
> neutral provisional style, lets passengers find a station (coverage, platforms, walks), a train
> run (stops, times, live state) and the connections after an arrival, and lets passengers at a
> station report anonymously the platform of a train or where it stopped (kept twelve months, used
> in no answer until validated). No source RailSpot may use
> publishes formations, platform assignments, stopping positions or real-time data yet, so coach
> positions are explicit unknowns and runs and connections stay on schedule, saying why.

## What is here

| Path                   | Content                                                                      |
| ---------------------- | ---------------------------------------------------------------------------- |
| `apps/api/`            | FastAPI service: domain, `/api/v1` resources, migrations, importers, CLI     |
| `apps/web/`            | Vue 3 + TypeScript web application (Italian, accessible, provisional styles) |
| `packages/api-client/` | TypeScript client generated from the OpenAPI contract                        |
| `tests/e2e/`           | Playwright end-to-end and accessibility tests                                |
| `data/`                | Data contracts (JSON Schemas), reference data with provenance, fixtures      |
| `tools/`               | Repository tooling: data validation, dependency licence check                |
| `infra/docker/`        | Production container images and NGINX configuration                          |
| `docs/`                | Product, architecture (ADRs), research, business, AI, design and security    |

## Quick start

Prerequisites: [nvm](https://github.com/nvm-sh/nvm) (or another Node.js version manager),
[uv](https://docs.astral.sh/uv/) 0.13 and, optionally, Docker. Python is installed by uv.

```bash
nvm install && nvm use
```

```bash
npm install --global pnpm@12.23.0
```

```bash
pnpm install && uv sync
```

```bash
pnpm check
```

Then run the API and the web application in two terminals (`pnpm dev:api`, `pnpm dev:web`) and open
<http://127.0.0.1:5173>, or run the production images:

```bash
docker compose up --build --wait
```

(with `RAILSPOT_DB_PASSWORD` set in `.env`, see [`.env.example`](.env.example)) and open
<http://127.0.0.1:8080>; <http://127.0.0.1:8080/api/v1/stations?q=milano> searches the station
catalogue and <http://127.0.0.1:8080/api/v1/rolling-stock> lists the rolling-stock catalogue. Full setup, workflow and troubleshooting:
[`CONTRIBUTING.md`](CONTRIBUTING.md).

## Main commands

| Command             | What it does                                                |
| ------------------- | ----------------------------------------------------------- |
| `pnpm check`        | Format check, lint, type-check, tests with coverage, build  |
| `pnpm test:e2e`     | Builds the web app and runs Playwright against the real API |
| `pnpm api:generate` | Regenerates the OpenAPI contract and the TypeScript client  |
| `pnpm format`       | Formats the code (Prettier, Ruff)                           |

## Documentation

- Operating rules for humans and AI agents: [`AGENTS.md`](AGENTS.md) (Claude: [`CLAUDE.md`](CLAUDE.md))
- Product: [vision](docs/product/VISION.md), [roadmap](docs/product/ROADMAP.md),
  [acceptance scenarios](docs/product/ACCEPTANCE_SCENARIOS.md), [sprints](docs/product/sprints/)
- Architecture: [overview](docs/architecture/OVERVIEW.md),
  [compatibility matrix](docs/architecture/COMPATIBILITY_MATRIX.md), [ADRs](docs/architecture/adr/)
- Collaboration: [handoff](docs/ai/HANDOFF.md), [decisions](docs/ai/DECISIONS.md),
  [review protocol](docs/ai/REVIEW_PROTOCOL.md)
- Design: [Claude Design brief](docs/design/DESIGN_HANDOFF.md)
- Security: [policy](SECURITY.md), [threat model](docs/security/THREAT_MODEL.md)

## Versions and releases

Released versions are Git tags without a `v` prefix, starting at `0.0.1`. semantic-release
publishes GitHub Releases from Conventional Commits every Sunday at 18:17 (Europe/Rome) when there
is something to release, after all quality gates pass
([ADR-0005](docs/architecture/adr/0005-versioning-and-release-process.md)).

## Licence

Proprietary — all rights reserved. The source code is publicly visible but **not open source**: no
licence is granted for use, copying, modification or distribution. The legal owner and licensing
terms are to be defined by the Project Owner.

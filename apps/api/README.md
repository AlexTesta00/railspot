# railspot-api

FastAPI application exposing the RailSpot platform over HTTP. In Sprint 0 it only provides the
operational foundation (application factory, settings, liveness probe, OpenAPI contract); railway
features arrive in later sprints (see [`docs/product/ROADMAP.md`](../../docs/product/ROADMAP.md)).

## Run locally

From the repository root:

```sh
pnpm dev:api        # uvicorn with auto-reload on http://127.0.0.1:8000
```

The interactive documentation is served at `/docs` outside production.

## Configuration

All settings come from `RAILSPOT_`-prefixed environment variables, documented in
[`.env.example`](../../.env.example). Nothing is read from files implicitly; to use a local
`.env` file pass it explicitly, for example `uv run --env-file .env uvicorn ...`.

## Layout

| Path                           | Responsibility                                            |
| ------------------------------ | --------------------------------------------------------- |
| `src/railspot_api/main.py`     | Application factory and ASGI entry point                  |
| `src/railspot_api/settings.py` | Immutable, validated runtime configuration                |
| `src/railspot_api/http/`       | HTTP presentation layer (FastAPI routers)                 |
| `tests/`                       | pytest suite (in-process HTTP tests through `TestClient`) |

Quality commands (`pnpm lint`, `pnpm typecheck`, `pnpm test`, ...) run from the repository root;
see [`CONTRIBUTING.md`](../../CONTRIBUTING.md).

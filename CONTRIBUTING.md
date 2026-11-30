# Contributing to RailSpot

Rules are defined in [`AGENTS.md`](AGENTS.md); this guide explains how to apply them day to day.

## 1. Set up

| Tool    | Version                        | How                                                             |
| ------- | ------------------------------ | --------------------------------------------------------------- |
| Node.js | exactly `.nvmrc` (26.13.1)     | `nvm install && nvm use`                                        |
| pnpm    | `packageManager` (12.23.0)     | Node.js 26 has no Corepack: `npm install --global pnpm@12.23.0` |
| uv      | ≥ 0.13.10                      | for example `brew install uv`                                   |
| Python  | `.python-version` (3.15.2)     | installed or reused automatically by uv                         |
| Docker  | recent Docker Engine / Desktop | database for the full test suite, container images, actionlint  |

```bash
pnpm install
```

```bash
uv sync
```

`pnpm install` also installs the Git hooks (lefthook): Prettier, ESLint and Ruff check the staged
files before each commit, and commitlint checks the message. Never bypass them with `--no-verify`.
Install the Playwright browser once with `pnpm --filter @railspot/e2e exec playwright install
--only-shell chromium`.

### Database for the tests

Copy `.env.example` to `.env`, set `RAILSPOT_DB_PASSWORD` (letters and digits only, for example
the output of `openssl rand -hex 24`), then start PostgreSQL/PostGIS:

```bash
docker compose up --detach --wait db
```

and point the tests at its disposable `railspot_test` database, in the shell that runs them:

```bash
export RAILSPOT_TEST_DATABASE_URL="postgresql+asyncpg://railspot:$RAILSPOT_DB_PASSWORD@127.0.0.1:5432/railspot_test"
```

Without it the database tests are skipped with their reason, and the coverage gate may fail: CI
always runs them. The tests empty and migrate `railspot_test`; never point them at `railspot`. On
Apple Silicon the PostGIS image runs under emulation, which is slower but works.

## 2. Daily workflow

1. Update main and create a branch: `feat/…`, `fix/…`, `refactor/…`, `docs/…`, `test/…`,
   `chore/…`, `ci/…` or `perf/…`.
2. Make small, atomic commits with their tests.
3. Run `pnpm check` (and `pnpm test:e2e` when the change affects the user interface or the API).
4. Open a pull request using the template; all checks must be green and every conversation
   resolved. Pull requests are merged with **rebase and merge** only.

Useful servers: `pnpm dev:api` (<http://127.0.0.1:8000>, docs at `/docs`) and `pnpm dev:web`
(<http://127.0.0.1:5173>, proxies `/api` and `/health` to the API).

## 3. Commit messages

Format: `type(scope): description` ([Conventional Commits](https://www.conventionalcommits.org/)),
imperative, lower case, no final period, header ≤ 100 characters. The scope is mandatory and comes
from [`commitlint.config.mjs`](commitlint.config.mjs); add a new scope in the pull request that
introduces the new area.

| Type                                                                  | Release effect (from 0.0.1) |
| --------------------------------------------------------------------- | --------------------------- |
| `fix`, `perf`                                                         | patch (0.0.2)               |
| `feat`                                                                | minor (0.1.0)               |
| any type with `BREAKING CHANGE:` footer or `!`                        | major (1.0.0)               |
| `docs`, `test`, `refactor`, `chore`, `ci`, `build`, `style`, `revert` | none                        |

Examples: `feat(prediction): implement coach position calculation`,
`fix(routing): prevent inaccessible platform transitions`, `docs(architecture): document
prediction engine boundaries`.

## 4. Tests and quality gates

| Level             | Where                                       | Command               |
| ----------------- | ------------------------------------------- | --------------------- |
| Python unit/API   | `apps/api/tests/`                           | `pnpm test:py`        |
| Database          | `apps/api/tests/` against PostGIS           | `pnpm test:py`        |
| Tooling           | `tools/tests/`                              | `pnpm test:py`        |
| Data contracts    | `data/` against `data/schemas/`             | `pnpm data:validate`  |
| Licence policy    | `tools/license-policy.json`                 | `pnpm licenses:check` |
| Module boundaries | `[tool.importlinter]` in `pyproject.toml`   | `pnpm lint`           |
| OpenAPI contract  | `apps/api/tests/test_openapi_contract.py`   | `pnpm test:py`        |
| Client drift      | `packages/api-client/src/generated.spec.ts` | `pnpm test:js`        |
| Web unit          | `apps/web/src/**/*.spec.ts`                 | `pnpm test:js`        |
| End-to-end        | `tests/e2e/specs/`                          | `pnpm test:e2e`       |
| Coverage gates    | backend 80%, frontend 75%                   | `pnpm test:coverage`  |

`pnpm check` reproduces the CI quality-gates job. CI also runs the end-to-end tests, the container
smoke test, the macOS and Windows portability checks and the security scans.

Validate workflow files locally with the same actionlint image as CI:

```bash
docker run --rm -v "$PWD:/repo" --workdir /repo rhysd/actionlint:1.7.12
```

## 5. Changing the API contract

1. Change the FastAPI endpoint or model in `apps/api`.
2. Run `pnpm api:generate`: it rewrites `apps/api/openapi.json` and `packages/api-client/src/generated/`.
3. Commit the source change together with both generated outputs. Inside `/api/v1`, changes must be
   backward compatible.

## 6. Dependencies

- JavaScript: `pnpm add --filter @railspot/web <package>@<version>` (or `--workspace-root` for
  tooling). Versions are saved exactly; packages younger than 3 days are refused by design.
- Python: add an exact pin (`name==x.y.z`) to the relevant `pyproject.toml`, then `uv lock` and
  `uv sync`.
- A dependency that wants to run install scripts must be reviewed and listed in `allowBuilds`
  (`pnpm-workspace.yaml`).
- Every third-party licence must be allowed by `tools/license-policy.json` (`pnpm licenses:check`,
  [licence register](docs/research/LICENSING.md)); an exception needs a waiver with its reason and
  Project Owner approval.
- Explain new dependencies in the pull request; prefer the standard library and existing packages.
  Renovate proposes updates every Monday morning; review them like any other change.

## 7. Railway data

Data files live in `data/` and follow the conventions of [`data/README.md`](data/README.md): every
value carries its provenance or the reason it is unknown, and fixtures state their nature. Load
them into a database with the API's command line (`RAILSPOT_DATABASE_URL` must be set):

```bash
uv run railspot-api migrate
```

```bash
uv run railspot-api import-reference
```

A timetable of an enabled source (today only `trenord-gtfs`) is imported from a file a person
downloaded from the source, stating when it was downloaded (UTC):

```bash
uv run railspot-api import-gtfs --source trenord-gtfs --retrieved-at 2026-11-28T21:54:00Z trenord.zip
```

Expired timetables, disabled sources and malformed files are refused with the reason.

To refresh a timetable — needed before each timetable change: the timetable year starts on the
second Sunday of December (next on 2026-12-13), with a further change in mid-June:

1. Read the source's record in the [source study](docs/research/DATA_SOURCES.md) and its licence
   page: if the terms changed, stop and update the study and the registry first.
2. Download the file from the address in the registry, by hand, and note the time in UTC.
3. Import it with `import-gtfs`, as above. The import replaces the previous timetable of the
   source and prints the service dates it covers; check that they include the coming weeks.
4. Never commit the downloaded file.

The OpenStreetMap layout of a pilot station (platform edges and walkways, D-0041) comes from one
Overpass API request per station, made by hand within the service's usage limits (about 10,000
requests and 1 GB a day; never as a backend of an application). The query takes the station's
position from the catalogue and selects, within 800 m, the railway platforms, platform edges,
stops, stations and tracks, and, within 500 m, the walkways, stairs, corridors, lifts, escalators,
track crossings and entrances, with every node they use:

```text
[out:json][timeout:120];
(
  nwr["railway"~"^(platform|platform_edge|stop|station|halt|platform_section)$"](around:800,LAT,LON);
  nwr["public_transport"~"^(platform|stop_position|station|stop_area)$"](around:800,LAT,LON);
  way["railway"="rail"](around:800,LAT,LON);
  way["highway"~"^(footway|pedestrian|steps|corridor|elevator)$"](around:500,LAT,LON);
  nwr["highway"="elevator"](around:500,LAT,LON);
  nwr["conveying"](around:500,LAT,LON);
  node["railway"="crossing"](around:800,LAT,LON);
  node["entrance"](around:500,LAT,LON);
);
(._; >;);
out body qt;
```

Post it to `https://overpass-api.de/api/interpreter` (as `data=`), retry with growing pauses when
the server answers 502 or 504, note the time of the successful answer in UTC, and import the file:

```bash
uv run railspot-api import-osm --station brescia --retrieved-at 2026-11-29T11:07:28Z osm-brescia.json
```

The import replaces the station's layout and prints its platform edges, the sides found and the
walkways. Refresh a layout when the station changes or before guidance depends on it, never
commit the extract, and keep the attribution "© OpenStreetMap contributors" wherever the layer
is shown; the derivation rules are those of `apps/api/src/railspot_api/infrastructure/osm.py`.

After importing, list the gaps of the imported maps (platforms no walkway reaches, platforms the
walkways do not join, implausible walks) and refresh the report of the pilot stations; fixes
belong in OpenStreetMap, made by its contributors, never in RailSpot:

```bash
uv run railspot-api map-gaps --station riccione --station rimini --station brescia --station firenze-santa-maria-novella --station bologna-centrale --station milano-centrale --station roma-termini --station napoli-centrale > docs/research/MAP_GAPS.md && pnpm format
```

A new
data source needs a record in the [source study](docs/research/DATA_SOURCES.md), an entry in
`data/reference/sources.json` and a row in the [licence register](docs/research/LICENSING.md) in
the same pull request; it stays disabled until its authorization is `not-required` or `obtained`.

## 8. Documentation and decisions

Update the relevant documentation in the same pull request. Significant decisions get an ADR in
[`docs/architecture/adr/`](docs/architecture/adr/) and an entry in the
[decision log](docs/ai/DECISIONS.md); sprint work updates [`docs/ai/HANDOFF.md`](docs/ai/HANDOFF.md).

## 9. Troubleshooting

- **`ERR_PNPM_UNSUPPORTED_ENGINE` or engine errors**: run `nvm use`; the Node.js version must match
  `.nvmrc` exactly.
- **A just-released version cannot be installed**: expected; the 3-day minimum release age applies.
- **Ports already in use**: Playwright reuses running servers on ports 8000 and 4173 locally; for
  Compose set `RAILSPOT_WEB_PORT` and `RAILSPOT_API_PORT`.
- **`CERTIFICATE_VERIFY_FAILED` from Python tools on macOS** with the python.org installer: run its
  `Install Certificates.command`.

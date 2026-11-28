# ADR-0011: Persistence stack

- Status: Accepted (reversible; adopted by the coding agent and documented)
- Date: 2026-11-29

## Context

The roadmap introduces PostgreSQL/PostGIS and Alembic migrations in Sprint 2, together with the
first railway entities. The constraints are:

- the domain is pure Python with immutable data ([`AGENTS.md`](../../../AGENTS.md) §4);
- every railway value keeps its provenance, as in the data contracts
  ([ADR-0009](0009-data-contracts-and-reference-data.md));
- the dependency licence policy rejects LGPL licences without a waiver
  ([licence register](../../research/LICENSING.md));
- imports are bulk loads: the Trenord timetable alone has 90,553 stop times and 385,197 service
  dates;
- the live-data adapters of later sprints are I/O-bound.

## Decision

- **PostgreSQL 18 with PostGIS 3.7.** Development and CI use the `postgis/postgis:18-3.7` image,
  pinned by digest. PostgreSQL 19.0, released on 2026-11-19, waits for its first minor releases and
  for managed-service support; Renovate will propose it.
- **SQLAlchemy 2.1 Core, not the ORM.** Tables are declared in code and queries are explicit;
  repositories map rows to the frozen domain dataclasses. The ORM's identity map and mutable
  entities add nothing to an immutable domain.
- **asyncpg** (Apache-2.0) **through SQLAlchemy's asyncio extension**: async endpoints, one
  `AsyncEngine` per process, and the driver's `COPY` support for bulk imports. The domain stays
  synchronous.
- **Alembic with hand-written migrations.** Every migration has a downgrade, and the tests run
  upgrade, downgrade and upgrade again against PostGIS.
- **Spatial data as `geography(Point, 4326)`**, queried through PostGIS functions; no GeoAlchemy2
  while points are the only geometry.
- **Provenance in the database**: each sourced attribute is stored as a value column, a `jsonb`
  provenance and an unknown reason. A `CHECK` constraint enforces the sourced shape (value with
  provenance, or a reason), and another one forbids enabling a source without an authorization of
  `not-required` or `obtained`.
- **Configuration and degradation**: `RAILSPOT_DATABASE_URL` is a secret setting. The API starts
  without a database, `GET /ready` reports whether the database is reachable and migrated, and
  database-backed resources answer `503` when it is not. API queries run under a statement timeout.
- **Tests**: domain, application and HTTP tests need no database. Repository and migration tests
  use the database named by `RAILSPOT_TEST_DATABASE_URL`. They are mandatory in the CI quality
  gates and skipped, with their reason, where no Linux container can run (the macOS and Windows
  portability jobs).

## Consequences

- The full local test suite and its coverage gate need the Compose database
  (`docker compose up --detach --wait db`).
- On Apple Silicon the PostGIS image runs under emulation, since it is published for `amd64` only:
  slower, but adequate for development and tests.
- The future hosting decision must offer PostgreSQL 18 with PostGIS 3.7 or a later version.
- Code that touches the database is asynchronous; the domain and its tests are not.

## Alternatives considered

- **psycopg 3**: the reference driver, licensed LGPL-3.0-only; it would need a policy waiver.
- **pg8000** (BSD-3-Clause, pure Python, synchronous): viable, but slower and without an async
  path for the live adapters.
- **SQLAlchemy ORM**: rejected for the reasons above; Core is enough for explicit repositories.
- **GeoAlchemy2**: useful for complex geometries; to be reconsidered with the platform geometry of
  Sprint 5.
- **SQLite or SpatiaLite in tests**: their behaviour differs from PostgreSQL's; tests must run
  against the production engine.
- **testcontainers**: starts containers from the tests, at the cost of the `docker` client
  dependency chain; Compose locally and service containers in CI cover the same need.

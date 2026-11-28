# data

Data contracts and curated data of RailSpot. Everything here is validated by
`pnpm data:validate` (also part of `pnpm test`).

| Directory    | Content                                                                                 |
| ------------ | --------------------------------------------------------------------------------------- |
| `schemas/`   | JSON Schemas (Draft 2020-12): the contracts every data file and future provider follows |
| `reference/` | Curated reference data with provenance: source registry, station catalogue, coverage    |
| `fixtures/`  | Synthetic or simulated data for tests and acceptance scenarios — never real-time data   |

## Conventions

- Every document declares its schema with a relative path: `"$schema": "../schemas/station.schema.json"`.
  Schemas reference each other with relative `$ref` values, so editors resolve them too.
- **No value without provenance.** Railway facts use the `sourced` shape: either
  `{ "value": …, "provenance": { … } }` or `{ "value": null, "unknown_reason": "…" }`. A provenance
  names the source, when RailSpot retrieved the datum, its status (`scheduled`, `observed`,
  `inferred`, `reported`), optional validity bounds, the evidence URL and, when stated, the
  uncertainty ([`schemas/provenance.schema.json`](schemas/provenance.schema.json)).
- Timestamps are UTC with a `Z` suffix; service dates are calendar dates in Europe/Rome.
- Reserved keys, checked across files: a string under `source` or inside a `sources` list is a
  source id of `reference/sources.json`; a string under `station` is a station id of
  `reference/stations.json`; a string under `study` or `documentation` is a `path#anchor` link,
  relative to the repository root, to a heading of a Markdown document. Ids are kebab-case and
  unique.
- Fixtures state their `nature` (`simulated`, `historical`, `synthetic`) and are never read as
  current information.

## Third-party data and licences

Values copied from third-party sources keep the licence of their source. Files that contain such
values list the required attribution in their `attribution` member, and
[`docs/research/LICENSING.md`](../docs/research/LICENSING.md) records each source's obligations.
The proprietary licence of the repository does not apply to third-party data.

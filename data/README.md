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

## How the station catalogue was built

[`reference/stations.json`](reference/stations.json) holds the seven pilot stations, built once on
2026-11-28 from two queries:

1. OpenStreetMap, public Overpass API, database state of 2026-11-28T22:05:28Z, retrieved at
   2026-11-28T22:06:26Z. The node ids are the `railway=station` nodes named after each pilot
   station:

   ```text
   [out:json][timeout:25];
   node(id:283986433,12294127310,6067258870,12294207488,251904108,1835203780,9126486961);
   out meta;
   ```

2. ERA RINF, public SPARQL endpoint (<https://rinf.data.era.europa.eu/endpoint>), retrieved at
   2026-11-28T22:07:10Z. `IT13516` was added to test the Rimini `uic_ref` and does not exist:

   ```sparql
   PREFIX era: <http://data.europa.eu/949/>
   SELECT ?op ?uopid ?name WHERE {
     VALUES ?uopid { "IT07101" "IT05071" "IT01700" "IT05043" "IT06421" "IT08409" "IT09218" "IT13516" }
     ?op a era:OperationalPoint ;
         era:uopid ?uopid ;
         era:opName ?name .
   }
   ORDER BY ?uopid
   ```

Field rules: the name is the OpenStreetMap `name`, `corroborated` when it equals the RINF
operational-point name ignoring case; the location is the position of the station node,
`unverified` and not the position of any platform; the OpenStreetMap and RINF ids are `verified`
(each register is authoritative for its own ids); the UIC code is the community-mapped `uic_ref`,
`unverified` when its last five digits equal those of the RINF id and `conflicting` otherwise
(Rimini). `observed_at` is the last edit of the OpenStreetMap node.

## How the coverage register is kept

[`reference/coverage.json`](reference/coverage.json) has one entry per pilot station and
dimension. `sources` lists the candidate sources whose terms could allow commercial use (allowed,
allowed with conditions, or unclear) and whose coverage of the station is known or network-wide;
sources whose terms forbid reuse are left out and discussed in the
[source study](../docs/research/DATA_SOURCES.md). A status moves above `candidate` only with
evidence: `authorized` needs the source's registry entry to allow use for the whole dimension,
`integrated` needs an importer or adapter in the code, and `validated` needs measured accuracy.

## Loading into the database

The API's command line loads these files: `railspot-api import-reference` replaces the source
registry, the station catalogue and the coverage register in one transaction, after checking them
again ([CONTRIBUTING](../CONTRIBUTING.md#7-railway-data)). The API image ships `reference/` with the
code of each release, and the Compose `migrate` job imports it before the API starts.

## How the rolling-stock catalogue was built

[`reference/rolling-stock.json`](reference/rolling-stock.json) lists the main types that serve the
pilot stations. It was built once, on 2026-11-29, from one Wikidata request (CC0), retrieved at
2026-11-29T00:17:05Z:

```text
https://www.wikidata.org/w/api.php?action=wbgetentities&props=info|labels|claims&languages=it&format=json&ids=Q370895|Q987422|Q141219030|Q48011456|Q1023756|Q56653843|Q681965
```

Field rules: the name is the Italian label of the item; the Wikidata id is `verified`; the overall
length is the item's length (P2043) when it has one, in metres, `unverified` or `corroborated`
when another source agrees. Wikidata states no car count, car length or door position for any of
these types, and the figures of manufacturers and operators wait for a legal opinion (licence
register), so those facts are unknown, each with its reason. `observed_at` is the last edit of the
item.

## Synthetic formations

[`fixtures/formations/`](fixtures/formations/) holds invented units and formations for testing the
geometric model, with positions worked out by hand. Their nature is always `synthetic`: they never
enter the reference catalogue or an API response.

# Licence register

What RailSpot may do with third-party data and software, and what it must do in return. Task
S01-C04 ([sprint plan](../product/sprints/SPRINT_01.md)). Evidence for every dataset is in the
[source study](DATA_SOURCES.md). **This is an engineering assessment, not legal advice**; the items
marked for counsel need a lawyer before the commercial beta.

RailSpot's own licence is still a placeholder (`UNLICENSED` / `LicenseRef-Proprietary`) until the
Project Owner decides the legal owner and the licence (decision D-0015). It never applies to
third-party data, which keeps the licence of its source.

## 1. Datasets

### In the repository today

| Source                                                                             | Where                                                                                               | Licence                                                                          | Obligations                                                                                                        | How they are met                                                                                                                                                        |
| ---------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [openstreetmap](DATA_SOURCES.md#openstreetmap)                                     | [`stations.json`](../../data/reference/stations.json): names, positions, OSM ids and `uic_ref` tags | ODbL 1.0                                                                         | Attribution "© OpenStreetMap contributors" with a link to the copyright page; share-alike for derivative databases | `attribution` member of the file; seven features extracted once, below the insubstantial threshold of the OSMF guideline, so the catalogue is not a derivative database |
| [era-rinf](DATA_SOURCES.md#era-rinf)                                               | `stations.json`: operational-point ids; the study: platform-edge counts, lengths and heights        | ERA copyright notice and RINF Terms of Use; data owned by RFI                    | Acknowledge the source; commercial reuse to be confirmed with ERA and RFI                                          | `attribution` member of the file; source line under the table of the study; no RINF value is shown to users before written confirmation: the API withholds them         |
| [railspot-project-owner](DATA_SOURCES.md#railspot-project-owner)                   | [`as-001.json`](../../data/fixtures/scenarios/as-001.json)                                          | Internal                                                                         | None                                                                                                               | Marked as simulated                                                                                                                                                     |
| [fhwa-mutcd](DATA_SOURCES.md#fhwa-mutcd)                                           | `apps/api/src/railspot_api/application/walking_speeds.py`: two design walking speeds                | U.S. federal government work, no copyright in the United States (17 U.S.C. §105) | None; RailSpot cites the source                                                                                    | The citation and the provenance of every walking time                                                                                                                   |
| [railspot-passenger-observations](DATA_SOURCES.md#railspot-passenger-observations) | The `passenger_observations` table (migration 0005), never in the repository                        | Internal                                                                         | None; reports hold nothing about the person                                                                        | Twelve months of retention, and no use in answers until validated                                                                                                       |

### Candidates

| Source                                                                                                                                                         | Licence                                       | Obligations or restrictions                                       | Decision                                                                     |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------- | ----------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| [trenord-gtfs](DATA_SOURCES.md#trenord-gtfs)                                                                                                                   | CC BY 4.0                                     | Attribution "Trenord", link to the licence, indication of changes | Enabled (Sprint 2): `railspot-api import-gtfs`; attribution in API responses |
| [toscana-trenitalia-gtfs](DATA_SOURCES.md#toscana-trenitalia-gtfs)                                                                                             | "CC-BY", version not stated                   | Attribution; version to confirm                                   | Usable once the version is confirmed                                         |
| [wikidata](DATA_SOURCES.md#wikidata)                                                                                                                           | CC0 1.0                                       | None; RailSpot records the source anyway                          | Usable                                                                       |
| [wikipedia](DATA_SOURCES.md#wikipedia)                                                                                                                         | CC BY-SA 4.0                                  | Attribution, share-alike (reach over databases: counsel)          | Only to find primary sources                                                 |
| [swiss-formation-open-data](DATA_SOURCES.md#swiss-formation-open-data)                                                                                         | opendata.swiss terms (commercial use allowed) | Attribution terms to confirm                                      | Reference model only                                                         |
| [era-eratv](DATA_SOURCES.md#era-eratv)                                                                                                                         | ERA copyright notice                          | Acknowledgement; register-specific terms not checked              | Not used yet                                                                 |
| NAP NeTEx files ([Trenitalia](DATA_SOURCES.md#nap-trenitalia-netex), [Italo](DATA_SOURCES.md#nap-italo-netex), [regional](DATA_SOURCES.md#nap-regional-netex)) | Not stated ("All rights reserved" footer)     | Unknown                                                           | Not shipped until the licence is clarified                                   |
| [rolling-stock-manufacturers](DATA_SOURCES.md#rolling-stock-manufacturers)                                                                                     | All rights reserved                           | Isolated figures as facts: counsel                                | Not used yet                                                                 |
| RFI boards, website and partner services; ViaggiaTreno; Trenitalia and Italo websites; community feeds                                                         | Proprietary or non-commercial                 | Reproduction and reuse forbidden without consent                  | Not usable                                                                   |

### Rules

- Third-party values keep the licence of their source. A file that contains them lists the
  required attribution in its `attribution` member ([`data/README.md`](../../data/README.md)). The
  source registry records the attribution text of every source whose licence requires one, and
  every API response that contains a source's data carries that text.
- OpenStreetMap-derived data stays in a separate, attributable layer, so that ODbL share-alike
  applies only to it; mixing it with proprietary data needs a documented decision and a legal
  opinion. The Project Owner adopted this layer on 2026-11-29 (D-0041): the station layer of
  Sprint 5 (platform edges and walkways) is a derivative database, offered under ODbL when used
  publicly, either as a machine-readable copy or as the documented query and derivation rules that
  rebuild it (ODbL 1.0 §4.6).
- The report of the map gaps of the pilot stations ([`MAP_GAPS.md`](MAP_GAPS.md), D-0086) is
  produced from that layer: it holds counts, track numbers, lengths and links to map elements, no
  geometry or tags, and carries the attribution "© OpenStreetMap contributors" with the licence
  (ODbL 1.0 §4.3).
- A source can feed RailSpot only when its registry entry allows it
  ([`sources.json`](../../data/reference/sources.json): `enabled` requires an authorization of
  `not-required` or `obtained`), and its adapter implements the obligations above from the start
  ([provider contract](../architecture/PROVIDER_CONTRACT.md)).
- Retention limits and validity periods are part of the data: expired data are never shown as
  current.
- A new source needs a record in the study, an entry in the registry and a row here, in the same
  pull request.

## 2. Software dependencies

`pnpm licenses:check` checks the declared licence of every third-party JavaScript and Python
dependency against [`tools/license-policy.json`](../../tools/license-policy.json). It runs in
`pnpm check` and in the CI quality gates; changes to the policy need Project Owner approval.

- **Allowed:** 0BSD, Apache-2.0, BlueOak-1.0.0, BSD-2-Clause, BSD-3-Clause, CC0-1.0, ISC, MIT,
  MIT-0, MPL-2.0, OFL-1.1, PSF-2.0, Python-2.0, Unlicense, Zlib, and the LLVM-exception. MPL-2.0 is
  a file-level copyleft that is acceptable for unmodified dependencies. The SIL Open Font Licence
  1.1 (approved on 2026-11-30, D-0074) covers the fonts of the visual identity: they may be bundled
  and served with the application, not sold on their own, and their licence text ships with
  them.
- **Rejected unless waived:** any other licence (for example GPL, LGPL, AGPL, EUPL, SSPL,
  non-commercial Creative Commons licences), a missing or unknown licence, and a malformed SPDX
  expression.
- **Expressions:** `OR` passes when one alternative is allowed, `AND` when every operand is,
  `WITH` when both the licence and the exception are.
- **Python metadata:** the PEP 639 `License-Expression` first, then a short `License` field, then
  the trove classifiers; a few common licence names are mapped to SPDX identifiers.
- **Waivers** name the ecosystem, the package and the exact licence, with a reason and a review
  date. Current waivers, both development-only tooling of semantic-release that is never
  distributed: `npm` (Artistic-2.0) and `spdx-exceptions` (CC-BY-3.0).
- **Fonts (Sprint 11):** `@fontsource/atkinson-hyperlegible-next` and
  `@fontsource/atkinson-hyperlegible-mono` 5.3.0 (OFL-1.1), Atkinson Hyperlegible by the Braille
  Institute, served by RailSpot itself; their licence is in `third-party-notices.txt`.
- **Result on 2026-11-30:** 690 third-party packages (638 npm, 52 PyPI), 2 waived, 0 violations.
  Until Sprint 11 the check listed only the root's JavaScript dependencies (493 packages): it now
  lists every workspace package's, which added 197, all within the policy.
  `httpx2` (BSD-3-Clause), already checked as a test dependency, ships in the API image since
  Sprint 7 with `httpcore2` and `idna` (BSD-3-Clause) and `truststore` (MIT); `anyio` and `h11` were
  already there.

### Limits

- The check reads declared licences; it does not scan source files for embedded third-party code.
- Operating-system packages of the container base images are not covered.
- The web build emits `third-party-notices.txt`, served next to the application, with the name,
  version, licence and licence text of every bundled package and of the API client runtime that
  `@hey-api/openapi-ts` generates into `packages/api-client`; a bundled package without a licence
  text fails the build.

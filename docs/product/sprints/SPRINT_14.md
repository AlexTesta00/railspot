# Sprint 14 — Plausible walks

- Start: 2026-11-30, after the Project Owner approved Sprint 13 and chose option A of its report
  (D-0083).
- Goal: every walk between two platforms is checked against the straight distance between them; a
  walk the map makes implausible is answered as unknown with its reason, on the station page and in
  the connections; a report lists, for each pilot station, the gaps of the map behind the
  implausible or missing walks, so that they can be fixed in OpenStreetMap.
- Why: in Sprint 13 the steps exposed walks the map gets wrong, such as 3.6 km along seven
  platforms at Napoli Centrale, and pairs of platforms without any walk at Bologna Centrale (R-20).
- Out of scope: editing OpenStreetMap (fixes are made by people, under the community's rules, not
  by RailSpot); walking times; new downloads of the map.
- Branch: `feat/s14-plausible-walks`, merged into `main` through one pull request.
- Status: **in progress.**

## Rules for this sprint

- The check withholds, it never corrects: a walk is shown as the map gives it or not at all; no
  connection is added and no length is shortened.
- The bound is the Project Owner's decision, taken on figures measured on the eight pilot stations;
  it is a check of the map, not a validated model of walking.
- An implausible walk says why: its length, the distance between the platforms and the bound.
- The report of the gaps holds counts, track numbers and links to map elements, with the
  attribution; no extract of the map enters the repository and nothing is downloaded again.

## Tasks

### S14-C01 — Close the Sprint 13 handoff

- Commit: `docs(ai): record the sprint 13 approval and merge`.

### S14-C02 — Plan the sprint

- Objective: this document and decision D-0083.
- Commit: `docs(product): plan sprint 14 plausible walks`.

### S14-C03 — Measure the walks and agree the bound

- Objective: every walk between two platforms of the eight pilot stations, shortest and step-free,
  measured against the straight distance between its platforms; candidate bounds, with what each
  would withhold, put to the Project Owner, who decides.

### S14-C04 — A walk checked against its platforms

- Objective: in the domain, the distance between two platforms, the bound and the check of a walk;
  property tests that no walk is shorter than the distance between its platforms and that the check
  only withholds.
- Commit: `feat(stations): check a walk against the distance between its platforms`.

### S14-C05 — Implausible walks in the API

- Objective: the walk resource answers an implausible walk as unknown, with its length, the
  distance and the bound; connections leave implausible pairs out of the walk bounds and count them
  apart; the contract and the client follow.
- Commit: `feat(api): answer an implausible walk as unknown`.

### S14-C06 — Implausible walks on the screens

- Objective: the station page and the connections say in Italian when the map gives an implausible
  walk, with its figures.
- Commit: `feat(web): say when the map gives an implausible walk`.

### S14-C07 — The gaps of the station maps

- Objective: a command that reads the stored layouts and lists, per station, the groups of platforms
  the walkways do not join, the pairs without a walk and the implausible pairs, with links to the
  map elements; run on the eight pilot stations and recorded in `docs/research/MAP_GAPS.md` with the
  attribution.
- Commits: `feat(stations): list the gaps of a station map`,
  `docs(research): record the map gaps of the pilot stations`.

### S14-C08 — Report and handoff

- Objective: the ADR, the registers, this report, the handoff and the pull request.
- Commit: `docs(ai): add the sprint 14 report and handoff`.

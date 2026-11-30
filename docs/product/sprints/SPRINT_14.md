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
- Status: **completed on 2026-11-30, awaiting the Project Owner's approval.**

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

## Plan and outcome

Commit references are those of the branch; the rebase merge gives the commits new identifiers on
`main`, which the first task of the next sprint records.

| ID      | Task                                  | Outcome                                                                                                                                                                                                             | Commits                         |
| ------- | ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| S14-C01 | Close the Sprint 13 handoff           | Approval, option A, merge and commit references on `main` recorded; the roadmap gave Sprint 14 to the plausible walks                                                                                               | `998fb4f`                       |
| S14-C02 | Plan the sprint                       | This plan and decision D-0083                                                                                                                                                                                       | `1f6b912`                       |
| S14-C03 | Measure the walks and agree the bound | 2934 walks of the eight pilot stations measured (below); the Project Owner chose three times the distance between the platforms plus 400 m (D-0084)                                                                 | this report                     |
| S14-C04 | A walk checked against its platforms  | The distance between two platforms, the bound and the check in the domain, with property tests; the walk use case withholds an implausible walk, the connections leave its pair out and count it (D-0085, ADR-0025) | `086a3e5`                       |
| S14-C05 | Implausible walks in the API          | The walk resource returns the check with its provenance and an implausible walk as unknown with its figures; the walk assessment counts the implausible pairs; the contract and the client follow                   | `43525ca`, `26bf39b`            |
| S14-C06 | Implausible walks on the screens      | The station page says in Italian that the map gives a walk too long to be credible, with its figures, and to follow the signs; a connection card counts the pairs left out                                          | `e5345e1`                       |
| S14-C07 | The gaps of the station maps          | `railspot-api map-gaps` and the report of the pilot stations with the attribution (D-0086); the coverage register says how many walks each station withholds                                                        | `3725a2c`, `868c614`, `987dd5a` |
| S14-C08 | Report and handoff                    | This report, the handoff, the registers and the pull request                                                                                                                                                        | the closing commits             |

### Deviations from the plan

- **The coverage register** now says, for each pilot station, how many of its walks the check
  withholds: its notes counted the walks found as if all were usable (an addition).
- **A layout refuses a platform without a node**, which the distance between platforms could not
  measure (an addition found while writing the check).

## Measuring the walks (S14-C03)

Every walk between the platforms of two tracks of the eight pilot stations, shortest and step-free,
was measured on 2026-11-30 in the layouts re-imported in Sprint 13 (OpenStreetMap, unverified on
site): 2934 walks between distinct platforms, each against two straight distances, between the
nearest mapped points of its two platforms and between its own two ends. Walks withheld by each
candidate bound, shortest and step-free:

| Bound                                        | Six stations                                             | Roma Termini | Napoli Centrale |
| -------------------------------------------- | -------------------------------------------------------- | ------------ | --------------- |
| 3 × distance between platforms + 400 m       | 0 and 0                                                  | 0 and 81     | 239 and 225     |
| 3 × distance between the walk's ends + 200 m | 0 and 0                                                  | 0 and 49     | 210 and 198     |
| 2 × distance between platforms + 200 m       | 4 and 8 at Firenze S.M.N., 28 and 28 at Bologna Centrale | 8 and 271    | 259 and 242     |

The six stations are Riccione, Rimini, Brescia, Firenze S.M.N., Bologna Centrale and Milano
Centrale; Roma Termini has 453 walks of each kind and Napoli Centrale 300 shortest and 276
step-free. The distance between a walk's ends misses the walks that run along a whole platform and
back, whose ends move apart with the walk itself: at Napoli Centrale it keeps walks of up to 1.5 km
between platforms 25 to 50 m apart. The distance between the platforms needs an allowance of about
the length of a platform, which also withholds long step-free walks of Roma Termini to its remote
platforms (1 Est, 2 Est, 25 to 29), some of which may be real. The Project Owner chose the first
bound.

## The gaps of the pilot maps

From [`MAP_GAPS.md`](../../research/MAP_GAPS.md), generated from the same layouts:

| Station          | What the map lacks                                                                                                                                          |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Bologna Centrale | The platforms of tracks 16 and 17, and of 18 and 19, form groups of their own (127 pairs without a walk); the platform of track 2 misses walks to 27 tracks |
| Roma Termini     | No walk reaches track 20bis (31 pairs); 81 step-free walks implausible, most of them to 1 Est, 2 Est and 24 to 29                                           |
| Napoli Centrale  | 239 of 300 walks implausible, strung along the platforms end to end; no step-free walk reaches track 1                                                      |
| The other five   | No gap: every walk is found and plausible                                                                                                                   |

## What the work showed

- **Most of a station's map can be wrong while every walk exists**: at Napoli Centrale all 300
  pairs had a walk and 239 were absurd; counting the walks found overstated the station layer, as
  the coverage register did until this sprint.
- **No distance alone tells a map gap from a remote platform**: a walk along a whole platform to
  its far end looks the same at Napoli Centrale, where it is a gap, and at Roma Termini, where it
  may be real; the bound errs towards withholding, and on-site checks remain the remedy (R-20).
- **The gaps are specific enough to be fixed**: the report names the platforms and links their map
  elements, so a contributor can check them; after a fix the station is imported again.

## Problems found and solved during the sprint

| Problem                                                                                    | Resolution                                                                                          |
| ------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------- |
| The distance between a walk's ends lets zig-zags along the platforms pass                  | The Project Owner chose the distance between the platforms, with figures for both                   |
| The local plane gives distances that depend on its tangent point, by parts in ten thousand | One plane for each layout, at its lowest node; the property tests measure in the same plane         |
| A platform mapped in pieces breaks the chain of walks (track 2 at Bologna Centrale)        | Missing pairs are counted pair by pair, not inferred from the groups                                |
| The first local end-to-end run timed out waiting for its servers                           | The rerun, with the servers' log, started both in about a second and passed: a delay of the machine |

## Report

The quality-gate results, the repository state, the open problems and the review requests at
hand-over time are in [`docs/ai/HANDOFF.md`](../../ai/HANDOFF.md).

### Proposed Sprint 15 (not started)

| Option                          | Content                                                                                                                                                                                                                      |
| ------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A. Fresh maps, more stations    | With the Project Owner's approval of each download, fresh extracts of the eight pilot stations and of new stations chosen together, each imported, checked with the report of its gaps and recorded in the coverage register |
| B. Accounts (roadmap Sprint 15) | Authentication through an established provider (a provider and cost decision), profile and preferences such as step-free walks and walking pace, consent records                                                             |

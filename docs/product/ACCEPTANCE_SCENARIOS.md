# Acceptance scenarios

Reference journeys the system must eventually reconstruct automatically. They are **historical or
simulated**: trains, coaches, platforms and times below describe one real trip reported by the
Project Owner and must never be treated as permanent or current information.

## AS-001 — Riccione → Milano Centrale → Brescia, with a connection

Status: **not implementable yet** (needs the train digital twin, the station digital twin, the
transfer engine and authorized data — Sprints 3 to 7). Machine-readable fixture, marked as
simulated: [`data/fixtures/scenarios/as-001.json`](../../data/fixtures/scenarios/as-001.json).

### Given

| Leg | Train             | Coach | From            | To                                | Scheduled platform |
| --- | ----------------- | ----- | --------------- | --------------------------------- | ------------------ |
| 1   | Frecciarossa 8810 | 9     | Riccione        | Milano Centrale                   | Arrival: 16        |
| 2   | Frecciarossa 9727 | 6     | Milano Centrale | Brescia (passenger's destination) | Departure: 13      |

- Theoretical interchange time at Milano Centrale: **15 minutes**.
- The service date, scheduled times and train formations are not part of the reported data; the
  fixture must state them explicitly as assumptions or leave them unknown.

### Then the result includes

1. The estimated position of coach 9 on the arrival platform.
2. The recommended door for getting off.
3. The path through Milano Centrale from platform 16 to platform 13.
4. The estimated position of coach 6 on the departure platform.
5. The walking distance, when it can be computed.
6. The walking time.
7. The remaining margin:
   `transfer_margin = departure_time − arrival_time − transfer_duration − boarding_buffer`.
8. The provenance of every datum.
9. A reliability level that is backed by a validated model, or an explicit "unknown".
10. The list of missing information.

### And

- If the platform changes, the arrival is delayed or a walkway becomes unavailable, the result is
  recomputed; without a verified path the system returns a partial result.
- The system never suggests running or unsafe paths and never guarantees the connection.

### Worked through on 2026-11-29 (Sprint 6)

What RailSpot can say today, with the reported facts, the OpenStreetMap layout of Milano Centrale
(extract of 2026-11-29, not checked on site) and the walking speeds of the MUTCD (0.9144 to
1.2192 m/s, an assumption, ADR-0016). The trains of the scenario are reported, not taken from a
timetable: the 15 minutes are the reported theoretical interchange, not a scheduled window.

| Item                                                           | Result                                                                                                                                            |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1, 2, 4. Coach 9 and coach 6 along their platforms, door       | Unknown: no formation and no stopping position (Sprint 4 engine ready, no data)                                                                   |
| 3. Path from platform 16 to platform 13                        | 48.9 m between the nearest points of the two platforms, at the head of the tracks, with no stairs; also step-free                                 |
| 5. Walking distance                                            | 48.9 to 767.8 m: the coaches may stop anywhere along platforms 16 (329.9 m) and 13 (388.9 m)                                                      |
| 6. Walking time                                                | 0.7 to 14.0 min, on the level                                                                                                                     |
| 7. Margin, with the reported 15 minutes and no boarding buffer | 1.0 to 14.3 min: it fits on schedule, by one minute in the worst case                                                                             |
| 8. Provenance                                                  | Reported (scenario), OpenStreetMap (walk), FHWA MUTCD (speeds), RailSpot (computation)                                                            |
| 9. Reliability                                                 | Unknown: no model has been validated                                                                                                              |
| 10. Missing                                                    | Service date and scheduled times, formations, stopping positions, real-time platforms and delays, a boarding buffer, an on-site check of the walk |

Without the reported platforms, the walk between any two platforms of Milano Centrale spans 0 to
991 m and the margin −3.1 to 15 minutes: it depends on the platforms. Knowing the platforms turns
"depends" into "fits"; knowing where the coaches stop would narrow it further.

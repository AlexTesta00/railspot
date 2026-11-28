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

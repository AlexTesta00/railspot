# ADR-0010: Data-source strategy for the pilot

- Status: **Accepted** by the Project Owner on 2026-11-28 with the Sprint 1 data gate. Which
  organisations to contact, when, and whether to commission a legal opinion remain decision D-0025.
- Date: 2026-11-28

## Context

The [source study](../../research/DATA_SOURCES.md) of Sprint 1 found:

- **Static data with workable terms**: OpenStreetMap (ODbL) for station identity, platforms and
  partial navigation; regional timetables under CC BY (Trenord for Lombardy, Trenitalia for
  Tuscany); RINF platform lengths and heights for all seven pilot stations, public by law and
  reproducible with attribution, but owned by RFI, whose reuse terms are not stated.
- **National timetables without a licence**: Trenitalia's and Italo's NeTEx files on the National
  Access Point state no licence.
- **No lawful source for real-time status, platform assignment or train formation.** RFI's boards
  and ViaggiaTreno forbid reuse; RFI's real-time services are offered to railway undertakings;
  Regulation (EU) 2021/782 Art. 10 entitles railway undertakings, ticket vendors, tour operators and
  station managers, not a pure information service; formation data exist at RFI and at the
  operators but no third-party access is documented; no source publishes platform sectors or
  stopping marks.
- **A regulatory route**: Delegated Regulation (EU) 2017/1926, as amended by 2024/490, requires
  data holders to publish static platform information and, by 1 December 2025 on the comprehensive
  TEN-T network (1 December 2028 elsewhere), dynamic platform information through the National
  Access Point, under licences with as few restrictions as possible. On 2026-11-28 the Italian
  access point carried no such data.

## Decision

1. **Sprint 2 proceeds with static data only**: the domain model, the database and the station
   catalogue use OpenStreetMap and the CC BY regional timetables; RINF platform data are used for
   development and tests with attribution and are not shown to users until ERA and RFI confirm
   reuse in writing.
2. **No real-time, platform-assignment or formation feature is built on any source** until the
   [source registry](../../../data/reference/sources.json) records an authorization of `obtained`
   or `not-required` for it. The live-data sprint (roadmap Sprint 7) is gated on this.
3. **A data-acquisition track run by the Project Owner**: requests to the Ministry of
   Infrastructure and CCISS (licence of the access point, publication of dynamic and platform
   data), RFI (Art. 10 or a licence, ePIR, RINF reuse), ERA (RINF reuse), Trenitalia and Italo
   (timetable licence, coach order), Trenord and Regione Lombardia (E015), Regione Toscana (licence
   version), and a legal opinion on the questions listed in the study. The coding agent can draft
   the requests; only the Project Owner sends them.
4. **Fallback data, planned and disclosed**: on-site surveys of platform sectors and stopping
   marks at the pilot stations (a manual, safety-reviewed procedure, recorded as `reported` until
   verified) and passenger observations with consent (roadmap Sprint 9).
5. **Business option to evaluate**: becoming a ticket vendor or tour operator, or partnering with
   one, would make RailSpot a recipient under Art. 10. This is a commercial decision with costs
   (guarantees, obligations) for the Project Owner.
6. **ODbL separation**: OpenStreetMap-derived data live in separate, attributable tables and
   layers ([licence register](../../research/LICENSING.md)).

## Consequences

- Engineering can continue (Sprints 2 to 6 rely on static data, models and fixtures) while the
  data-acquisition track runs; product promises stay limited to what lawful data support.
- Risk R-01 (no lawful source for real time, platforms or formation) stays High until answers
  arrive; the coverage register shows every dimension as `candidate`.
- Timetable data expire with each timetable period (the current regional files on 2026-12-12), so
  importers must record validity and refuse to present expired data as current.

## Alternatives considered

- **Reading RFI boards, ViaggiaTreno or operator websites automatically**: rejected; their terms
  forbid reuse, database rights may apply, and the brief forbids scraping without authorization.
- **Community feeds** (BusOne): rejected; unofficial, partly non-commercial, unclear origin.
- **Pausing development until data agreements exist**: rejected; the domain, the geometry and the
  station model can be built and validated with static data and fixtures.
- **Piloting in a market with open formation data** (for example Switzerland, which publishes train
  formations as open data): not evaluated; a strategic choice for the Project Owner.

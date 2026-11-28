# Product vision

> RailSpot is a provisional name. This document distils the Project Owner's master development brief;
> it states requirements and hypotheses, not achieved results.

## Problem and promise

Passengers waiting for a train do not know where their coach will stop, and passengers changing
trains do not know how to reach the next train in time. RailSpot answers, before arrival and during
a connection:

1. On which platform will my train arrive?
2. Where will my coach stop?
3. In which zone of the platform should I wait?
4. Which door is best for getting off?
5. Where do I go for my connection?
6. How long will it take to reach the second train?
7. How much margin is left?
8. What changes if the train is delayed?
9. What do I do if the platform changes?

The value lies in the **prediction engine and the quality of the data** — train geometry, station
topology, physical models, statistics and navigation — not in displaying timetables.

## Scope

- **Market**: Italy first, then Europe. Long-term goal: every Italian station.
- **Operators**: Trenitalia, Italo, Trenord, then other national and regional operators.
- **Services**: high-speed, Intercity, Intercity Notte, regional, compatible international services.
- **Pilot stations**: Riccione, Rimini, Milano Centrale, Bologna Centrale, Roma Termini, Firenze
  Santa Maria Novella, Napoli Centrale. The implementation order depends on data availability and
  station complexity.

## Honesty rules

- A station or an operator is "supported" only when the data needed for reliable guidance exists.
- Timetable coverage, formation coverage, platform geometry and in-station navigation coverage are
  tracked and shown separately.
- Every result shows its data provenance, freshness and reliability, and what is missing. Partial
  results are preferred to invented ones.
- RailSpot is an information tool, never a train-control system. It never suggests running or
  unsafe paths and never guarantees that a connection will be made.

## Experience principles

- Mobile-first, accessible (target WCAG 2.2 AA), Italian first and ready for other languages.
- Works without geolocation: platform sectors, entrances, landmarks, authorized QR codes and
  positions relative to coaches are alternatives. Geolocation is optional and consent-based; the
  collection of observations requires a separate consent and limited retention.
- Ticket import (screenshots, PDFs, itineraries) comes later: deterministic parsers first, OCR when
  needed, user validation always, no unnecessary retention of PNRs, QR codes, names or originals.

## Business model (hypotheses to validate)

| Offer               | Hypothesis                                                                                                                  |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| RailSpot Free       | Essential information: platform when available, indicative coach position, essential transfer guidance                      |
| RailSpot Plus       | € 2.99 / month or € 24.99 / year: monitoring, advanced notifications, ticket import, multiple connections, history, offline |
| Trip Pass           | € 0.99 for 24 hours of premium features                                                                                     |
| Free trial          | 14 days of Plus, no credit card, one per account, automatic return to Free                                                  |
| RailSpot API        | From € 99 / month with quotas and overage pricing                                                                           |
| RailSpot Enterprise | White label, SDK, dedicated integrations, negotiated SLAs                                                                   |

All prices are hypotheses pending market analysis, willingness-to-pay studies, cost analysis and
commercial tests. Entitlements are decided by the backend only, and essential navigation is never
blocked by a paywall while a passenger is completing a connection. No partnership exists today.

Business documentation (business plan, market and competitive analysis, pricing, go-to-market,
financial model, unit economics, risk register) will live in `docs/business/`, starting during the
first sprints in parallel with technical validation; it will use verifiable sources and separate
observed data, hypotheses and goals.

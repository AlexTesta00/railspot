# Roadmap

Indicative weekly sprints, adapted to results. Each sprint starts only after the Project Owner
approves the previous sprint's report. **The availability and lawfulness of data are a gate** for
moving towards the commercial beta. Sprint numbers are unrelated to release versions.

| Sprint | Theme                  | Main outcomes                                                                                                                                                                                                               | Status                       |
| ------ | ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| 0      | Engineering foundation | Monorepo, minimal API and web app, toolchain, quality gates, CI, Renovate, semantic-release, governance docs, tag 0.0.1                                                                                                     | Completed                    |
| 1      | Data feasibility       | Source study (access, licence, commercial reuse, rate limits), initial station catalogue, provider contracts, fixtures, coverage register                                                                                   | Completed                    |
| 2      | Railway domain         | Entities, PostgreSQL/PostGIS, Alembic migrations, station and train-run search, import-contract checks                                                                                                                      | Completed                    |
| 3      | Train digital twin     | Rolling-stock catalogue, formations, orientation, coaches, doors                                                                                                                                                            | Completed                    |
| 4      | Geometric prediction   | Geometric engine, coordinate handling, initial uncertainty, prediction API, mathematical validation                                                                                                                         | Completed                    |
| 5      | Station digital twin   | PostGIS platforms, navigation graph, accessible paths, pilot stations                                                                                                                                                       | Completed                    |
| 6      | Transfer engine        | Connections, routing, walking-time estimates, margins, Milano Centrale scenario                                                                                                                                             | Completed                    |
| 7      | Live data              | Live-data layer on synthetic feeds (no source authorized): delays, cancellations, updates, freshness, fallback, cache                                                                                                       | Completed                    |
| 8      | Web experience         | Passenger flows on the neutral style (stations, train runs with live state, connections), i18n, accessibility; identity, maps, PWA and geolocation deferred                                                                 | Completed                    |
| 9      | Statistical prediction | Observation foundations: anonymous reports of platforms and stopping sectors, notice, 12-month retention, per-client limits; statistics wait for real reports                                                               | Completed                    |
| 10     | Private beta readiness | General rate limiting, container image scanning, privacy page, no client address in the logs, hosting options with their costs (ADR-0021); deployment deferred until the application is complete (D-0071)                   | Completed                    |
| 11     | Design                 | Identity "Segnaletica" chosen on a Claude Design canvas, design tokens with contrast checks, self-hosted Atkinson Hyperlegible, the web application on the new design with 320 px reflow                                    | Completed                    |
| 12     | Screens to come        | Six screens to come approved on the design canvas (where to wait, step-by-step walk, trip monitoring, without a network, installed); the installable application with the last results kept on the device                   | Completed                    |
| 13     | Step-by-step walks     | Walks between platforms step by step from the OpenStreetMap walkway graph (walks, stairs and escalators with their direction, lifts, underpasses and overpasses), shown as designed and checked on the eight pilot stations | Completed, awaiting approval |
| 14     | User management        | Authentication, profile, preferences, history, consent                                                                                                                                                                      | Planned                      |
| 15     | Monetization           | Entitlements, free trial, subscriptions, billing provider, pricing                                                                                                                                                          | Planned                      |
| 16     | Commercial beta        | Landing page, privacy-respecting analytics, onboarding, customer discovery, controlled beta; hosting and deployment (ADR-0021)                                                                                              | Planned                      |
| 17     | B2B platform           | Commercial API, API keys, quotas, developer documentation, partner dashboard                                                                                                                                                | Planned                      |

Business plan and customer discovery start during the first sprints, in parallel with technical
validation ([vision](VISION.md)).

Detailed plans and reports: [`sprints/`](sprints/). Reference acceptance scenarios:
[`ACCEPTANCE_SCENARIOS.md`](ACCEPTANCE_SCENARIOS.md).

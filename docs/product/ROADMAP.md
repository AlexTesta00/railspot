# Roadmap

Indicative weekly sprints, adapted to results. Each sprint starts only after the Project Owner
approves the previous sprint's report. **The availability and lawfulness of data are a gate** for
moving towards the commercial beta. Sprint numbers are unrelated to release versions.

| Sprint | Theme                  | Main outcomes                                                                                                                                                                                             | Status                       |
| ------ | ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| 0      | Engineering foundation | Monorepo, minimal API and web app, toolchain, quality gates, CI, Renovate, semantic-release, governance docs, tag 0.0.1                                                                                   | Completed                    |
| 1      | Data feasibility       | Source study (access, licence, commercial reuse, rate limits), initial station catalogue, provider contracts, fixtures, coverage register                                                                 | Completed                    |
| 2      | Railway domain         | Entities, PostgreSQL/PostGIS, Alembic migrations, station and train-run search, import-contract checks                                                                                                    | Completed                    |
| 3      | Train digital twin     | Rolling-stock catalogue, formations, orientation, coaches, doors                                                                                                                                          | Completed                    |
| 4      | Geometric prediction   | Geometric engine, coordinate handling, initial uncertainty, prediction API, mathematical validation                                                                                                       | Completed                    |
| 5      | Station digital twin   | PostGIS platforms, navigation graph, accessible paths, pilot stations                                                                                                                                     | Completed                    |
| 6      | Transfer engine        | Connections, routing, walking-time estimates, margins, Milano Centrale scenario                                                                                                                           | Completed                    |
| 7      | Live data              | Live-data layer on synthetic feeds (no source authorized): delays, cancellations, updates, freshness, fallback, cache                                                                                     | Completed                    |
| 8      | Web experience         | Passenger flows on the neutral style (stations, train runs with live state, connections), i18n, accessibility; identity, maps, PWA and geolocation deferred                                               | Completed                    |
| 9      | Statistical prediction | Observation foundations: anonymous reports of platforms and stopping sectors, notice, 12-month retention, per-client limits; statistics wait for real reports                                             | Completed                    |
| 10     | Private beta readiness | General rate limiting, container image scanning, privacy page, no client address in the logs, hosting options with their costs (ADR-0021); deployment deferred until the application is complete (D-0071) | Completed, awaiting approval |
| 11     | Design                 | Visual identity, design system and the screens of every flow with Claude Design, approved by the Project Owner, then implemented in the web application                                                   | Planned                      |
| 12     | User management        | Authentication, profile, preferences, history, consent                                                                                                                                                    | Planned                      |
| 13     | Monetization           | Entitlements, free trial, subscriptions, billing provider, pricing                                                                                                                                        | Planned                      |
| 14     | Commercial beta        | Landing page, privacy-respecting analytics, onboarding, customer discovery, controlled beta; hosting and deployment (ADR-0021)                                                                            | Planned                      |
| 15     | B2B platform           | Commercial API, API keys, quotas, developer documentation, partner dashboard                                                                                                                              | Planned                      |

Business plan and customer discovery start during the first sprints, in parallel with technical
validation ([vision](VISION.md)).

Detailed plans and reports: [`sprints/`](sprints/). Reference acceptance scenarios:
[`ACCEPTANCE_SCENARIOS.md`](ACCEPTANCE_SCENARIOS.md).

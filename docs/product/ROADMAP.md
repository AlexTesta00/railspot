# Roadmap

Indicative weekly sprints, adapted to results. Each sprint starts only after the Project Owner
approves the previous sprint's report. **The availability and lawfulness of data are a gate** for
moving towards the commercial beta. Sprint numbers are unrelated to release versions.

| Sprint | Theme                  | Main outcomes                                                                                                                             | Status                       |
| ------ | ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| 0      | Engineering foundation | Monorepo, minimal API and web app, toolchain, quality gates, CI, Renovate, semantic-release, governance docs, tag 0.0.1                   | Completed                    |
| 1      | Data feasibility       | Source study (access, licence, commercial reuse, rate limits), initial station catalogue, provider contracts, fixtures, coverage register | Completed                    |
| 2      | Railway domain         | Entities, PostgreSQL/PostGIS, Alembic migrations, station and train-run search, import-contract checks                                    | Completed                    |
| 3      | Train digital twin     | Rolling-stock catalogue, formations, orientation, coaches, doors                                                                          | Completed, awaiting approval |
| 4      | Geometric prediction   | Geometric engine, coordinate handling, initial uncertainty, prediction API, mathematical validation                                       | Planned                      |
| 5      | Station digital twin   | PostGIS platforms, navigation graph, accessible paths, pilot stations                                                                     | Planned                      |
| 6      | Transfer engine        | Connections, routing, walking-time estimates, margins, Milano Centrale scenario                                                           | Planned                      |
| 7      | Live data              | Authorized providers, platforms, delays, updates, fallback, cache                                                                         | Planned                      |
| 8      | Web experience         | Approved Claude Design integration, mobile-first UI, maps, i18n, PWA, accessibility, geolocation opt-in                                   | Planned                      |
| 9      | Statistical prediction | Observation collection, statistical baseline, uncertainty, validation                                                                     | Planned                      |
| 10     | User management        | Authentication, profile, preferences, history, consent                                                                                    | Planned                      |
| 11     | Monetization           | Entitlements, free trial, subscriptions, billing provider, pricing                                                                        | Planned                      |
| 12     | Commercial beta        | Landing page, privacy-respecting analytics, onboarding, customer discovery, controlled beta                                               | Planned                      |
| 13     | B2B platform           | Commercial API, API keys, quotas, developer documentation, partner dashboard                                                              | Planned                      |

Business plan and customer discovery start during the first sprints, in parallel with technical
validation ([vision](VISION.md)).

Detailed plans and reports: [`sprints/`](sprints/). Reference acceptance scenarios:
[`ACCEPTANCE_SCENARIOS.md`](ACCEPTANCE_SCENARIOS.md).

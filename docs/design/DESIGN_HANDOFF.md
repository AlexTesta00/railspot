# Design handoff brief for Claude Design

This brief gives Claude Design what it needs to propose RailSpot's visual identity, design system,
wireframes and user flows. **The identity is approved**: the Project Owner chose the direction
"Segnaletica" on 2026-11-30 from the design canvas
(<https://claude.ai/artifact/God9ci73g6T65iFF9CcBjG>, private to the Project Owner; D-0073,
[ADR-0022](../architecture/adr/0022-visual-identity-and-design-tokens.md)); its values are the
design tokens in [`packages/design-tokens/`](../../packages/design-tokens/), and the web application
uses them. The final design is implemented only after the Project Owner approves it (roadmap
Sprint 11, D-0071).

### Screens to come (approved on 2026-11-30, D-0077)

The page "Schermate future" of the same canvas
(<https://claude.ai/artifact/God9ci73g6T65iFF9CcBjG#page-schermate>) holds the reference for the
flows RailSpot cannot answer yet; what depends on data that do not exist is drawn on the synthetic
train 90001 at Alfa Centrale and labelled as illustrative:

- **Where to wait**: the passenger picks the coach; the answer names the sectors, the platform
  diagram shows where the coach may stop (hatched), where it certainly is (solid) and its doors, and
  an alternative hypothesis appears without a probability. **Today** the same screen says, for a
  real train, that the positions are unknown, lists what is missing and invites a report.
- **Step-by-step walk**: numbered steps with their lengths, lifts and stairs, the step-free choice,
  the walking time as a range without lifts, and the OpenStreetMap credit. **Built in Sprint 13**
  (ADR-0024) without the walking time per step and without sectors, which the map lacks; a walk
  the map makes implausible is withheld and said so with its figures (Sprint 14, ADR-0025).
- **Trip monitoring**: an alert of a change (platform, delay) at the top, then the arrival, the
  connection with its updated state and margin bar, and the departure, each with the age of its
  live data; never a promise, never an invitation to run.
- **Without a network**: a status banner with the time the result was kept and a retry, above the
  kept result (D-0078).
- **Installed application**: the launch screen in blu notte with the mark, the home-screen icon and
  its adaptive version with the rail and the spot inside the safe zone.

## 1. Product vision

RailSpot tells passengers where to wait on the platform for their coach, which door to use, and how
to reach a connecting train in time — with honest uncertainty and visible data provenance. See
[`docs/product/VISION.md`](../product/VISION.md) for scope, honesty rules and business hypotheses.

## 2. Target users and personas

Personas are **hypotheses to validate** through customer discovery; they are not research results.

| Persona                          | Situation                                                                    | Needs                                                                              |
| -------------------------------- | ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| Occasional high-speed traveller  | Seat reservation in a given coach, a connection with a short margin, luggage | Where to wait, which door, the path to the next train, the margin                  |
| Daily regional commuter          | Knows the stations, travels at peak hours                                    | Glanceable positioning, platform changes, delays                                   |
| Passenger with reduced mobility  | Needs step-free paths, lifts, more time                                      | Accessible routes only, realistic walking times, lift availability when verifiable |
| Foreign or first-time visitor    | Unfamiliar large station, language barrier (later locales)                   | Landmarks, clear step-by-step guidance, no reliance on local knowledge             |
| B2B integrator (travel platform) | Wants to embed guidance in purchased itineraries                             | API documentation, usage, quotas, reliability information                          |

## 3. Key user journeys

1. **Wait in the right place** — find the train, choose or confirm the coach, see the platform
   zone (sector, landmark) where the coach is expected to stop.
2. **Make a connection** — enter arrival and departure trains with coaches; get the recommended
   door, the path through the station, walking time, remaining margin and uncertainty.
3. **React to a change** — a delay, a platform change or an unavailable walkway updates the
   guidance and clearly highlights what changed.
4. **Cope with missing data** — a partial result states what is known, what is not, and why.
5. **Lose connectivity** — in an underpass the last result stays visible, explicitly marked as
   possibly outdated.
6. **Upgrade** — Free → trial → subscription, without ever blocking essential guidance while a
   passenger is completing a connection.

Reference scenario for flows: AS-001, Riccione → Milano Centrale → Brescia
([acceptance scenarios](../product/ACCEPTANCE_SCENARIOS.md)).

## 4. Screens and proposed sitemap

| Screen                  | Purpose                                                        |
| ----------------------- | -------------------------------------------------------------- |
| Landing page            | Value proposition, coverage honesty, entry to search           |
| Train search            | Find a train run by number, route and date                     |
| Coach selection         | Formation diagram, choose or confirm the coach                 |
| Platform positioning    | Where to wait on the platform, door recommendation             |
| Connection setup        | Two trains, coaches, accessibility preferences, luggage        |
| Station navigation      | Step-by-step path, map, time and margin                        |
| Trip monitoring         | Live updates of a saved trip, change alerts                    |
| History                 | Past trips (Plus)                                              |
| Profile                 | Preferences (walking speed profile, accessibility), consents   |
| Pricing                 | Offers (hypotheses, loaded from the backend, never hard-coded) |
| Free trial              | Activation and clear expiry date                               |
| Subscription management | Plan, renewal, cancellation (through the billing provider)     |
| B2B dashboard           | API keys, usage, quotas (separate area)                        |

The information architecture and URL structure are open for Claude Design to propose; Italian
public pages per station and per connection are expected to matter for search-engine traffic.

## 5. Functional requirements relevant to design

- Every prediction shows **provenance** (source), **freshness** (age, validity) and **status**
  (scheduled, observed, inferred).
- Directions never rely only on left/right: when orientation is uncertain, use identifiable
  landmarks, platform sectors and coach numbers.
- Geolocation is optional and consent-based; every flow works without it (manual position,
  sectors, entrances, landmarks, authorized QR codes).
- The interface never suggests running or unsafe shortcuts and never promises that a connection
  will be made.
- All user-facing text is Italian first, through i18n keys; layouts must accommodate longer
  translations later.

## 6. Components needed

Search with autocomplete · train-run card · formation diagram and coach picker · linear platform
diagram with sectors, coach positions and uncertainty bands · door recommendation · route steps
with map · margin indicator · confidence/reliability badge (including "not available") ·
provenance and freshness note · change alert (platform, delay, walkway) · stale-data banner ·
offline banner · empty state · error state · loading skeletons · non-blocking entitlement prompt ·
pricing table · trial status · subscription summary · B2B tables and usage charts.

## 7. Screen states (each screen must define all of them)

| State        | Meaning                                                                    |
| ------------ | -------------------------------------------------------------------------- |
| Loading      | Request in flight; keep layout stable, announce progress politely          |
| Success      | Complete result with provenance and freshness                              |
| Partial data | Some elements known, others missing; list what is missing and why          |
| Unknown      | The system cannot estimate (for example no formation data); say so plainly |
| Stale data   | Data older than its validity; keep it visible but clearly marked           |
| Error        | Request failed; explain and offer a retry without losing input             |
| Offline      | No connectivity; show the last known result with its age                   |
| Limited      | Too many requests in a short time; ask to wait a moment and offer a retry  |
| Empty        | Nothing to show yet (no trips, no history); guide to the next action       |

The live implementation already shows loading, success and error for the service status
(`apps/web/src/components/ServiceStatus.vue`).

## 8. What is implemented on the neutral style (Sprints 8 to 10)

The first passenger flows exist, in Italian, on the provisional neutral styles and routes (D-0054,
D-0056); Claude Design may change their structure and must give them their identity:

- `/stazioni` — search by name; `/stazioni/:id` — coverage per data dimension, platforms with
  their mapped length, the walk between two platforms (optionally step-free), and a link to the
  connections at that station.
- `/treni` — runs of a number on a date, each with its stops, scheduled times in Italian time and
  live state (fresh, stale with its age, cancelled, or the reason there is none).
- `/coincidenze` — the arriving train, the date, the station chosen by name and a window; each
  arrival and departure with the times its window uses, the walk, walking time and margin as
  ranges, and the state explained without any promise.

On a station page, passengers can also report anonymously the platform of a train or the sector
where its front or a numbered coach stopped (Sprint 9, ADR-0018): the notice and an explicit
confirmation come before sending, and every refusal is explained in Italian.

Sprint 10 added a privacy page (`/privacy`), linked from the footer of every page and from the
report form, that says what RailSpot processes and what is still undecided; it needs the same
identity as the rest. Every resource is limited per client (D-0067): a passenger who sends too many
requests in a short time is asked to wait a moment, with a retry.

Every screen has its loading, success, unknown, empty and error states, shows the sources and
credits of the data, and passes automatic WCAG 2.2 A and AA checks. Unknown values are said in
Italian; the API's English reason is available as a technical detail (D-0055).

## 9. API responses

Implemented today (conventions: [ADR-0012](../architecture/adr/0012-api-conventions-for-railway-data.md)):

```text
GET /health                          liveness
GET /api/v1/stations?q=&lat=&lon=    station search by name and by distance
GET /api/v1/stations/{id}            one station
GET /api/v1/coverage?station=        what RailSpot can and cannot tell, per data dimension
GET /api/v1/train-runs?number=&service_date=   scheduled runs of a number on a date
GET /api/v1/rolling-stock[/{id}]     train types, with their (mostly unknown) geometry
GET /api/v1/coach-positions?number=&service_date=&stop_id=   where the coaches will be at a stop
GET /api/v1/stations/{id}/platforms  platform edges, from OpenStreetMap
GET /api/v1/stations/{id}/paths?from_track=&to_track=&step_free=   walk between two platforms
GET /api/v1/connections?number=&service_date=&station_id=&window_minutes=   connections after an arrival
GET /api/v1/live-feeds               state of the configured live feeds (none today)
POST /api/v1/observations           anonymous report of a passenger at a station
```

What designs must handle in these responses:

- **Sourced values**: every railway value is either `{value, provenance}` or
  `{value: null, unknown_reason}`. An unknown is a normal state with a reason to show, not an
  error; the provenance says where the value comes from, when it was obtained and its status.
- **Withheld values**: some values exist but may not be shown (their source's terms are not
  confirmed); they arrive as unknowns whose reason says so.
- **Attributions**: each response lists the credits its sources require (for example
  "© OpenStreetMap contributors"); they must be visible wherever the data is shown.
- **Several runs for one number**: a train number can name two runs on the same date; the
  interface must let the passenger pick the right one (line, route, headsign, times).
- **Not covered versus not found**: a train-run answer lists the timetables consulted and whether
  each covers the date, so "no such train" and "date not covered" are different messages.
- **Platforms**: always unknown for now, with the reason; never invent one.
- **Coach positions** ([ADR-0014](../architecture/adr/0014-placement-along-a-platform.md)):
  positions are metres along the platform from its start. Every car and door has where it may
  be and where it certainly is, which can be nothing; under alternatives (for example the
  direction of arrival) a coach can have several separate stretches where it may be. Designs
  must show ranges, never a single exact point, and must suggest no probability. Doors carry
  their sides relative to the direction of travel and whether they are on the platform
  (`within`, `partly` or `beyond` its ends); sectors are the letters on the platform signs.
  Today every real stop answers with an unknown that lists the missing inputs.
- **Platforms and walks** ([ADR-0015](../architecture/adr/0015-station-layer-from-openstreetmap.md)):
  they come from OpenStreetMap, as mapped and not checked on site, with "© OpenStreetMap
  contributors" always visible. A platform's length is its mapped length, not where doors open,
  and the side of its track can be unknown. A walk is a length with its stairs, escalators and
  lifts, optionally step-free: never a walking time, never "safe" or "guaranteed", and never across
  tracks. A station or a pair of tracks without a walk gets a reason to show.
- **Connections** ([ADR-0016](../architecture/adr/0016-connections-and-walking-speeds.md)): each
  departure has a scheduled window and, where the station has a layout, a walk, a walking time and
  a margin as ranges, with a state: `fits`, `depends` (on the platforms or the pace) or
  `too-short`. Show the notice that comes with every answer (on schedule only, delays unknown,
  stairs and lifts not included), never a guarantee and never a countdown that suggests running.
- **Live states** ([ADR-0017](../architecture/adr/0017-live-data-layer.md)): a train run keeps its
  scheduled calls and has a `live` value: expected times per call (stated, or carried over from an
  earlier call), skipped stops and cancellations, with the source, its time, a freshness (`fresh`
  or `stale`) and an age; or a reason why there are none. A stale value must stay visible but
  clearly marked old; "no live information" is not "on time". In connections each side says
  whether it uses a live or a scheduled time, a cancelled or skipped departure has no assessment,
  and the notice changes when expected times are used. No source is enabled today, so every
  real answer carries the reason.
- **Errors**: problem details (`application/problem+json`); `503` means the service is temporarily
  unavailable and can be retried; `429` means the client sent too many requests (type
  `urn:railspot:problem:too-many-requests`) or reports (`too-many-reports`) and should wait the
  `Retry-After` delay.

**Draft, not implemented** — responses for paths and transfers are expected to carry these
dimensions, to be specified in Sprints 5–6; designs should leave room for each of them:

```text
result        the guidance itself (zone, door, path, times)
provenance    sources, acquisition and observation times, validity, status (scheduled|observed|inferred)
uncertainty   none | range (e.g. metres along the platform) | distribution | unknown, plus the method
completeness  list of missing elements and the reason
```

## 10. Accessibility constraints (target WCAG 2.2 AA)

- Text contrast ≥ 4.5:1 (large text ≥ 3:1), non-text contrast ≥ 3:1; outdoor readability in
  sunlight argues for more.
- Never convey meaning by colour alone (pair with text or icons); no red/green-only states.
- Visible focus that is never obscured (2.4.11); full keyboard operability; logical focus order.
- Targets ≥ 24 × 24 CSS px (2.5.8); 44 px recommended for primary mobile actions.
- Reflow at 320 px width and 200% text zoom without loss; respect `prefers-reduced-motion`.
- Alternatives to dragging (2.5.7); consistent help location (3.2.6); no redundant entry (3.3.7);
  accessible authentication without cognitive tests (3.3.8).
- Dynamic changes (delays, platform changes) announced through live regions without stealing focus.

Automated checks (axe-core) run in the end-to-end tests; manual checks remain necessary.

## 11. Mobile-first requirements

One-handed, glanceable use while walking with luggage; noisy and crowded stations; intermittent
connectivity underground; battery-conscious; installable as a PWA later. Desktop layouts derive from
mobile, not the other way round.

## 12. Visualising uncertainty

- No false precision: show zones, sectors or ranges unless the model's uncertainty is small enough
  to justify a point.
- Reliability labels only when backed by a validated model; otherwise "reliability not available".
- Show 95% (or any) intervals only if the model was built and validated for that coverage.
- Make scheduled, observed and inferred data visually and textually distinct.
- Show data age and switch to the stale state when validity expires.
- The transfer margin is a time with its uncertainty, never a promise.

## 13. What we need back from Claude Design

1. Visual identity proposals (name treatment, logo, palette, typography) for Project Owner approval.
2. Design tokens in a machine-readable format (W3C Design Tokens Community Group JSON preferred),
   to become `packages/design-tokens/` and be shared by web and mobile.
3. Wireframes and high-fidelity mobile-first mockups for the screens above, with every state.
4. Component specifications with variants, states and accessibility annotations (labels, focus
   order, live regions).
5. Italian copy guidelines (tone, terminology for platforms, sectors, coaches, doors).

Return the material through the Project Owner; the coding agent implements it only after approval
and records the hand-over in [`docs/ai/HANDOFF.md`](../ai/HANDOFF.md).

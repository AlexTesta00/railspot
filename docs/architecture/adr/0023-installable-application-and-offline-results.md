# ADR-0023: Installable application and results without a network

- Status: Accepted (what is kept and for how long is the Project Owner's decision D-0078; the
  mechanism is adopted by the coding agent)
- Date: 2026-11-30

## Context

Passengers lose the network in underpasses and on trains, when they most need the last answer
(journey 5 of the design brief). The approved screens include the installed application and a
result shown without a network with its age (D-0077). The Content Security Policy allows no origin
but RailSpot's own, and the repository prefers small modules of its own to new dependencies.

## Decision

- **Installable.** The build emits a web app manifest whose name and description come from the
  Italian catalogue and whose colours come from the design tokens; it opens the application on its
  own in blu notte. Its icons are the mark, plain and adaptive, rendered from `favicon.svg` by
  `pnpm icons:generate` with the Chromium of the end-to-end tests and committed.
- **A service worker of RailSpot's own**, bundled by Vite as `/sw.js` with nothing shared with the
  application, registered only in production builds:
  - reads of `/api/v1` go to the network; a successful answer is kept, stamped with the instant it
    arrived (`X-RailSpot-Saved-At`); when the network fails, the kept answer is returned;
  - the application's page and its hashed files are kept, so it opens without a network;
  - anything else passes untouched: reports and other writes, the health check, other origins.
- **Bounds (D-0078).** At most 50 answers, none older than 24 hours; older and surplus answers are
  deleted when an answer is kept and when a new version takes over. They stay on the device and are
  never sent anywhere.
- **Honest display.** An answer that comes from the device carries its time: every screen shows
  "Senza rete: questo è il risultato salvato alle …" above it, with a retry; the service status
  says the service cannot be reached.
- **Rules apart from wiring.** What is kept and for how long lives in `src/offline/rules.ts`, tested
  on its own; `sw.ts` only wires it to the service worker's events, and the end-to-end tests check
  it in Chromium with the network cut.

## Consequences

- A passenger who searched before losing the network sees that answer, with its time, for up to a
  day; a search never made online cannot be answered offline.
- The privacy page says what is kept, for how long and how to delete it; whether a cache of
  answers on the device needs a notice is part of the legal opinion of D-0025.
- A new release replaces the application's cached files when its service worker takes over.
- The end-to-end flows block the service worker, which would bypass their synthetic answers; one
  spec allows it to test the offline behaviour.

## Alternatives considered

- **A Workbox-based plugin**: well tested, but a dozen dependencies for a few rules.
- **Keeping answers in `localStorage`**: synchronous, small and outside the request path; the
  service worker also covers the application's own files.
- **Cache first for answers**: faster, but shows old timetables while the network works.

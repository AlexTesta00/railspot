/**
 * Synthetic answers of the RailSpot API for the end-to-end flows.
 *
 * The end-to-end API runs without a database, so the flows run on answers the browser receives
 * from this module instead. They are the synthetic fixtures of the web application's unit tests,
 * typed by the generated client: names, times, tracks and walks are made up and describe no real
 * station or train.
 */
import type { Page, Route } from "@playwright/test";

import {
  COVERAGE,
  connectionAnswer,
  LIVE_ARRIVAL,
  PLATFORMS,
  runList,
  STATION,
  syntheticRun,
  WALK,
} from "../../../apps/web/src/testing/fixtures";

type Answer = (url: URL) => unknown;

/** Path patterns of the API and the synthetic answer each gets. */
const ANSWERS: readonly (readonly [RegExp, Answer])[] = [
  [
    /^\/api\/v1\/stations$/,
    () => ({
      results: [{ station: STATION.station, distance_m: null }],
      attributions: STATION.attributions,
    }),
  ],
  [/^\/api\/v1\/stations\/alfa$/, () => STATION],
  [/^\/api\/v1\/stations\/alfa\/platforms$/, () => PLATFORMS],
  [
    /^\/api\/v1\/stations\/alfa\/paths$/,
    (url) => ({
      ...WALK,
      from_track: url.searchParams.get("from_track"),
      to_track: url.searchParams.get("to_track"),
      step_free: url.searchParams.get("step_free") === "true",
    }),
  ],
  [/^\/api\/v1\/coverage$/, () => COVERAGE],
  [/^\/api\/v1\/train-runs$/, () => runList([syntheticRun()])],
  [/^\/api\/v1\/connections$/, () => connectionAnswer([LIVE_ARRIVAL])],
  [
    /^\/api\/v1\/observations$/,
    () => ({
      id: "7f3c8e0a-0000-4000-8000-000000000000",
      kind: "platform",
      station_id: "alfa",
      train_number: "90001",
      service_date: "2026-12-01",
      track: "2",
      received_at: "2026-12-01T09:30:00Z",
      kept_until: "2027-12-01T09:30:00Z",
    }),
  ],
];

/** Answer the API's requests of `page` with the synthetic answers; others fail as not found. */
export async function useSyntheticApi(page: Page): Promise<void> {
  await page.route("**/api/v1/**", async (route: Route) => {
    const url = new URL(route.request().url());
    const answer = ANSWERS.find(([pattern]) => pattern.test(url.pathname));
    if (answer === undefined) {
      await route.fulfill({ status: 404, json: { title: "Not Found", status: 404, detail: "" } });
      return;
    }
    const created = route.request().method() === "POST";
    await route.fulfill({ status: created ? 201 : 200, json: answer[1](url) });
  });
}

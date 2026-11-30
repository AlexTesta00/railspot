/**
 * What the service worker keeps for use without a network, and for how long (D-0078, ADR-0023).
 *
 * Pure rules, tested on their own; `sw.ts` wires them to the service worker's events. Only answers
 * of RailSpot's own API to reads are kept, each stamped with the instant it arrived, on the device
 * only: at most {@link MAX_RESULTS} of them and none older than {@link KEEP_FOR_MS}.
 */

/** Header a kept answer carries: the instant it arrived, as an ISO 8601 UTC timestamp. */
export const SAVED_AT_HEADER = "X-RailSpot-Saved-At";
/** Longest time a kept answer is shown: 24 hours, in milliseconds. */
export const KEEP_FOR_MS = 24 * 60 * 60 * 1000;
/** Most answers kept at once. */
export const MAX_RESULTS = 50;
/** Cache of the application itself: its page and its hashed assets. */
export const SHELL_CACHE = "railspot-shell-v1";
/** Cache of the answers of the API. */
export const RESULTS_CACHE = "railspot-results-v1";

/** How the service worker handles a request. */
export type Handling = "result" | "asset" | "page" | "pass";

const ASSET_PATHS = ["/assets/", "/icons/"];
const ASSET_FILES = new Set(["/favicon.svg", "/manifest.webmanifest"]);

/**
 * How a request is handled: reads of the API are answered from the network and kept, the
 * application's files from the cache, pages from the network with the kept page as a fallback;
 * anything else (other origins, writes such as reports, the health check) passes untouched.
 */
export function handlingOf(method: string, url: URL, mode: string, origin: string): Handling {
  if (method !== "GET" || url.origin !== origin) {
    return "pass";
  }
  if (mode === "navigate") {
    return "page";
  }
  if (url.pathname.startsWith("/api/v1/")) {
    return "result";
  }
  if (ASSET_FILES.has(url.pathname) || ASSET_PATHS.some((path) => url.pathname.startsWith(path))) {
    return "asset";
  }
  return "pass";
}

/** Whether a kept answer is too old to show at `now` (milliseconds since the epoch). */
export function expired(savedAt: string | null, now: number): boolean {
  const kept = savedAt === null ? Number.NaN : Date.parse(savedAt);
  return !(now - kept < KEEP_FOR_MS);
}

/** A kept answer: its cache key and when it arrived. */
export interface Kept {
  readonly key: string;
  readonly savedAt: string | null;
}

/** The keys of the kept answers to delete at `now`: the expired ones, then the oldest beyond the bound. */
export function toForget(kept: readonly Kept[], now: number): string[] {
  // An answer without a time is always expired, so the current ones all have one.
  const current = kept
    .filter((entry): entry is Kept & { savedAt: string } => !expired(entry.savedAt, now))
    .map((entry) => ({ key: entry.key, at: Date.parse(entry.savedAt) }))
    .sort((first, second) => second.at - first.at);
  const keep = new Set(current.slice(0, MAX_RESULTS).map((entry) => entry.key));
  return kept.filter((entry) => !keep.has(entry.key)).map((entry) => entry.key);
}

/** A copy of an answer stamped with the instant it arrived, ready to be kept. */
export async function stamped(response: Response, now: Date): Promise<Response> {
  const headers = new Headers(response.headers);
  headers.set(SAVED_AT_HEADER, now.toISOString());
  return new Response(await response.arrayBuffer(), {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

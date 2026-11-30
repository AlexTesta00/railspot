/**
 * Outcome of a call to the RailSpot API, in the terms the views handle.
 *
 * The API's own error details are English and technical: the views show Italian messages chosen by
 * the outcome, never the details.
 */
export type ApiResult<T> =
  /** `savedAt`: the answer was kept for use without a network and arrived at that instant. */
  | { readonly kind: "ok"; readonly data: T; readonly savedAt?: string }
  | { readonly kind: "not-found" }
  | { readonly kind: "invalid" }
  | { readonly kind: "rate-limited" }
  | { readonly kind: "unavailable" };

/**
 * Header of an answer the service worker kept, with the instant it arrived. It repeats the
 * service worker's own constant (`src/offline/rules.ts`, which a test compares) because the
 * service worker is bundled apart, with nothing shared with the application.
 */
export const SAVED_AT_HEADER = "X-RailSpot-Saved-At";

/** Upper bound of every API request, so that a view never waits indefinitely. */
export const API_TIMEOUT_MS = 10_000;

/** What a call of the generated client resolves to when it does not throw. */
export interface ClientOutcome<T> {
  readonly data?: T;
  readonly error?: unknown;
  readonly response?: Response;
}

const NOT_FOUND = 404;
const UNPROCESSABLE = 422;
const TOO_MANY_REQUESTS = 429;

/**
 * Run a call of the generated client with a time limit and map its outcome.
 *
 * A 404 is a missing resource, a 422 an invalid query and a 429 a client that sent too many
 * requests in a short time; every other failure (a network error, a timeout, a server error or a
 * 503 while the database is unavailable) makes the service unavailable for now. An answer the
 * service worker kept, because the network failed, carries the instant it arrived.
 *
 * @param call - The client call, given the abort signal of the time limit.
 */
export async function settle<T>(
  call: (signal: AbortSignal) => Promise<ClientOutcome<T>>,
): Promise<ApiResult<T>> {
  try {
    const { data, error, response } = await call(AbortSignal.timeout(API_TIMEOUT_MS));
    if (error === undefined && data !== undefined) {
      const savedAt = response?.headers.get(SAVED_AT_HEADER) ?? null;
      return savedAt === null ? { kind: "ok", data } : { kind: "ok", data, savedAt };
    }
    if (response?.status === NOT_FOUND) {
      return { kind: "not-found" };
    }
    if (response?.status === UNPROCESSABLE) {
      return { kind: "invalid" };
    }
    if (response?.status === TOO_MANY_REQUESTS) {
      return { kind: "rate-limited" };
    }
    return { kind: "unavailable" };
  } catch {
    return { kind: "unavailable" };
  }
}

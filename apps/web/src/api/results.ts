/**
 * Outcome of a call to the RailSpot API, in the terms the views handle.
 *
 * The API's own error details are English and technical: the views show Italian messages chosen by
 * the outcome, never the details.
 */
export type ApiResult<T> =
  | { readonly kind: "ok"; readonly data: T }
  | { readonly kind: "not-found" }
  | { readonly kind: "invalid" }
  | { readonly kind: "rate-limited" }
  | { readonly kind: "unavailable" };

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
 * 503 while the database is unavailable) makes the service unavailable for now.
 *
 * @param call - The client call, given the abort signal of the time limit.
 */
export async function settle<T>(
  call: (signal: AbortSignal) => Promise<ClientOutcome<T>>,
): Promise<ApiResult<T>> {
  try {
    const { data, error, response } = await call(AbortSignal.timeout(API_TIMEOUT_MS));
    if (error === undefined && data !== undefined) {
      return { kind: "ok", data };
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

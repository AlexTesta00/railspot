/**
 * Anonymous reports of passengers at a station (API `POST /api/v1/observations`).
 *
 * The API answers problems a passenger can act on with a machine-readable type; the interface says
 * each in Italian and never shows the API's English detail.
 */
import {
  reportObservation,
  type ObservationReportModel,
  type RecordedObservationModel,
} from "@railspot/api-client";

import { API_TIMEOUT_MS } from "@/api/results";

/**
 * Version of the notice the form shows (`observations.notice` in the catalogue). It must equal the
 * API's `NOTICE_VERSION`; a new text of the notice needs a new version on both sides.
 */
export const NOTICE_VERSION = "2026-11-30";

/** Why the API refused a report, when the passenger can act on it. */
export type Refusal =
  "no-run-due" | "ambiguous-run" | "outdated-notice" | "too-many-reports" | "invalid";

/** The outcome of a report. */
export type ReportResult =
  | { readonly kind: "kept"; readonly data: RecordedObservationModel }
  | { readonly kind: "refused"; readonly reason: Refusal }
  | { readonly kind: "not-found" }
  | { readonly kind: "unavailable" };

/** What the passenger reports; the notice version and the confirmation are added here. */
export type ReportInput = Omit<ObservationReportModel, "notice" | "confirmed">;

const REFUSALS: ReadonlyMap<string, Refusal> = new Map([
  ["urn:railspot:problem:no-run-due", "no-run-due"],
  ["urn:railspot:problem:ambiguous-run", "ambiguous-run"],
  ["urn:railspot:problem:outdated-notice", "outdated-notice"],
  ["urn:railspot:problem:too-many-reports", "too-many-reports"],
]);

const NOT_FOUND = 404;
const UNPROCESSABLE = 422;
const TOO_MANY_REQUESTS = 429;

/** The RFC 9457 type of an error body, if it has one. */
function problemType(error: unknown): string | null {
  if (typeof error !== "object" || error === null || !("type" in error)) {
    return null;
  }
  return typeof error.type === "string" ? error.type : null;
}

/** Send a report the passenger confirmed, bounded in time. */
export async function report(input: ReportInput): Promise<ReportResult> {
  try {
    const { data, error, response } = await reportObservation({
      body: { ...input, notice: NOTICE_VERSION, confirmed: true },
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (error === undefined) {
      return { kind: "kept", data };
    }
    const status = response?.status;
    if (status === NOT_FOUND) {
      return { kind: "not-found" };
    }
    if (status === UNPROCESSABLE || status === TOO_MANY_REQUESTS) {
      return { kind: "refused", reason: REFUSALS.get(problemType(error) ?? "") ?? "invalid" };
    }
    return { kind: "unavailable" };
  } catch {
    return { kind: "unavailable" };
  }
}

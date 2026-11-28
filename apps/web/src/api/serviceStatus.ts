import { getHealth } from "@railspot/api-client";

/** Availability of the RailSpot API as perceived by the web application. */
export type ServiceStatus =
  { readonly kind: "online"; readonly version: string } | { readonly kind: "unavailable" };

/** Upper bound for the liveness request, so that the page never waits indefinitely. */
export const SERVICE_STATUS_TIMEOUT_MS = 5000;

/**
 * Query the API liveness probe.
 *
 * Network failures, timeouts, error responses and payloads that violate the contract all map to
 * `unavailable`: the interface only needs to know whether the service can be used right now.
 */
export async function fetchServiceStatus(): Promise<ServiceStatus> {
  try {
    const { data } = await getHealth({ signal: AbortSignal.timeout(SERVICE_STATUS_TIMEOUT_MS) });
    return data?.status === "ok"
      ? { kind: "online", version: data.version }
      : { kind: "unavailable" };
  } catch {
    return { kind: "unavailable" };
  }
}

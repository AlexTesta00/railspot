import { getHealth } from "@railspot/api-client";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { fetchServiceStatus, SERVICE_STATUS_TIMEOUT_MS } from "@/api/serviceStatus";

vi.mock("@railspot/api-client", () => ({ getHealth: vi.fn() }));

const getHealthMock = vi.mocked(getHealth);

describe("fetchServiceStatus", () => {
  beforeEach(() => {
    getHealthMock.mockReset();
  });

  it("reports the service online with the running version", async () => {
    getHealthMock.mockResolvedValue({ data: { status: "ok", version: "0.0.1" }, error: undefined });

    await expect(fetchServiceStatus()).resolves.toEqual({ kind: "online", version: "0.0.1" });
  });

  it("bounds the request with a timeout signal", async () => {
    getHealthMock.mockResolvedValue({ data: { status: "ok", version: "0.0.1" }, error: undefined });
    const timeout = vi.spyOn(AbortSignal, "timeout");

    await fetchServiceStatus();

    expect(timeout).toHaveBeenCalledWith(SERVICE_STATUS_TIMEOUT_MS);
    expect(getHealthMock).toHaveBeenCalledWith({ signal: timeout.mock.results[0]?.value });
  });

  it("reports the service unavailable on an error response", async () => {
    getHealthMock.mockResolvedValue({ data: undefined, error: { detail: "Bad Gateway" } });

    await expect(fetchServiceStatus()).resolves.toEqual({ kind: "unavailable" });
  });

  it("reports the service unavailable when the request fails", async () => {
    getHealthMock.mockRejectedValue(new TypeError("Failed to fetch"));

    await expect(fetchServiceStatus()).resolves.toEqual({ kind: "unavailable" });
  });
});

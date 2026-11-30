import { reportObservation } from "@railspot/api-client";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { NOTICE_VERSION } from "@/api/notice";
import { report } from "@/api/observations";

vi.mock("@railspot/api-client", () => ({ reportObservation: vi.fn() }));

const call = vi.mocked(reportObservation);
const INPUT = {
  kind: "platform" as const,
  station_id: "alfa",
  train_number: "90001",
  track: "3",
};
const KEPT = {
  id: "7f3c8e0a-0000-4000-8000-000000000000",
  kind: "platform" as const,
  station_id: "alfa",
  train_number: "90001",
  service_date: "2026-12-01",
  track: "3",
  received_at: "2026-12-01T09:30:00Z",
  kept_until: "2027-12-01T09:30:00Z",
};

function failing(status: number, error: unknown) {
  return { data: undefined, error, response: new Response(null, { status }) } as never;
}

describe("report", () => {
  beforeEach(() => {
    call.mockReset();
  });

  it("sends the report with the notice version and the confirmation", async () => {
    call.mockResolvedValue({ data: KEPT, error: undefined });

    await expect(report(INPUT)).resolves.toEqual({ kind: "kept", data: KEPT });
    expect(call).toHaveBeenCalledWith({
      body: { ...INPUT, notice: NOTICE_VERSION, confirmed: true },
      signal: expect.any(AbortSignal) as AbortSignal,
    });
  });

  it.each([
    [422, "urn:railspot:problem:no-run-due", "no-run-due"],
    [422, "urn:railspot:problem:ambiguous-run", "ambiguous-run"],
    [422, "urn:railspot:problem:outdated-notice", "outdated-notice"],
    [429, "urn:railspot:problem:too-many-reports", "too-many-reports"],
    [429, "urn:railspot:problem:too-many-requests", "too-many-requests"],
    [422, "about:blank", "invalid"],
  ])("maps a %i of type %s to a refusal (%s)", async (status, type, reason) => {
    call.mockResolvedValue(failing(status, { type, title: "x", status, detail: "x" }));

    await expect(report(INPUT)).resolves.toEqual({ kind: "refused", reason });
  });

  it("treats a validation error without a problem type as invalid", async () => {
    call.mockResolvedValueOnce(failing(422, { detail: [{ msg: "x" }] }));
    await expect(report(INPUT)).resolves.toEqual({ kind: "refused", reason: "invalid" });

    call.mockResolvedValueOnce(failing(422, null));
    await expect(report(INPUT)).resolves.toEqual({ kind: "refused", reason: "invalid" });

    call.mockResolvedValueOnce(failing(422, { type: 7 }));
    await expect(report(INPUT)).resolves.toEqual({ kind: "refused", reason: "invalid" });
  });

  it("reports an unknown station, and an unavailable service otherwise", async () => {
    call.mockResolvedValueOnce(failing(404, { type: "about:blank" }));
    await expect(report(INPUT)).resolves.toEqual({ kind: "not-found" });

    call.mockResolvedValueOnce(failing(503, { type: "about:blank" }));
    await expect(report(INPUT)).resolves.toEqual({ kind: "unavailable" });

    call.mockRejectedValueOnce(new TypeError("offline"));
    await expect(report(INPUT)).resolves.toEqual({ kind: "unavailable" });
  });
});

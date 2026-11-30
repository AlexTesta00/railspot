import { describe, expect, it, vi } from "vitest";

import { API_TIMEOUT_MS, settle, type ClientOutcome } from "@/api/results";

function respond<T>(outcome: ClientOutcome<T>) {
  return () => Promise.resolve(outcome);
}

describe("settle", () => {
  it("returns the data of a successful call", async () => {
    await expect(settle(respond({ data: { answer: 42 } }))).resolves.toEqual({
      kind: "ok",
      data: { answer: 42 },
    });
  });

  it("marks an answer kept for use without a network with the instant it arrived", async () => {
    const response = new Response(null, {
      status: 200,
      headers: { "X-RailSpot-Saved-At": "2026-11-30T08:42:00.000Z" },
    });

    await expect(settle(respond({ data: { answer: 42 }, response }))).resolves.toEqual({
      kind: "ok",
      data: { answer: 42 },
      savedAt: "2026-11-30T08:42:00.000Z",
    });
  });

  it("bounds every call with a time limit", async () => {
    const timeout = vi.spyOn(AbortSignal, "timeout");
    const call = vi.fn(respond({ data: 1 }));

    await settle(call);

    expect(timeout).toHaveBeenCalledWith(API_TIMEOUT_MS);
    expect(call).toHaveBeenCalledWith(timeout.mock.results[0]?.value);
  });

  it.each([
    [404, "not-found"],
    [422, "invalid"],
    [429, "rate-limited"],
    [503, "unavailable"],
    [500, "unavailable"],
  ])("maps an error response with status %i to %s", async (status, kind) => {
    const outcome = { error: { detail: "x" }, response: new Response(null, { status }) };

    await expect(settle(respond(outcome))).resolves.toEqual({ kind });
  });

  it("treats a failed request as an unavailable service", async () => {
    await expect(settle(() => Promise.reject(new TypeError("offline")))).resolves.toEqual({
      kind: "unavailable",
    });
    await expect(settle(respond({ error: { detail: "x" } }))).resolves.toEqual({
      kind: "unavailable",
    });
  });
});

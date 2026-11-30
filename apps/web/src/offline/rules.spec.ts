import { describe, expect, it } from "vitest";

import { SAVED_AT_HEADER as APPLICATION_HEADER } from "@/api/results";
import {
  expired,
  handlingOf,
  KEEP_FOR_MS,
  MAX_RESULTS,
  SAVED_AT_HEADER,
  stamped,
  toForget,
} from "@/offline/rules";

const ORIGIN = "https://railspot.example";
const NOW = Date.parse("2026-11-30T10:00:00Z");

function at(offsetMs: number): string {
  return new Date(NOW + offsetMs).toISOString();
}

describe("handlingOf", () => {
  it.each([
    ["GET", "/api/v1/train-runs?number=2931", "cors", "result"],
    ["GET", "/assets/index-abc123.js", "cors", "asset"],
    ["GET", "/icons/icon-192.png", "no-cors", "asset"],
    ["GET", "/favicon.svg", "no-cors", "asset"],
    ["GET", "/manifest.webmanifest", "cors", "asset"],
    ["GET", "/treni?numero=2931", "navigate", "page"],
    ["POST", "/api/v1/observations", "cors", "pass"],
    ["GET", "/health", "cors", "pass"],
    ["GET", "/third-party-notices.txt", "no-cors", "pass"],
  ])("handles %s %s (%s) as %s", (method, path, mode, handling) => {
    expect(handlingOf(method, new URL(path, ORIGIN), mode, ORIGIN)).toBe(handling);
  });

  it("lets requests to other origins pass", () => {
    const url = new URL("https://elsewhere.example/api/v1/stations");

    expect(handlingOf("GET", url, "cors", ORIGIN)).toBe("pass");
  });
});

describe("expired", () => {
  it("keeps an answer for 24 hours and no longer", () => {
    expect(expired(at(-KEEP_FOR_MS + 1), NOW)).toBe(false);
    expect(expired(at(-KEEP_FOR_MS), NOW)).toBe(true);
    expect(expired(at(0), NOW)).toBe(false);
  });

  it("drops an answer without a valid time", () => {
    expect(expired(null, NOW)).toBe(true);
    expect(expired("not a time", NOW)).toBe(true);
  });
});

describe("toForget", () => {
  it("forgets the expired answers and the oldest beyond the bound", () => {
    const kept = Array.from({ length: MAX_RESULTS + 3 }, (_, index) => ({
      key: `answer-${String(index)}`,
      savedAt: at(-index * 60_000),
    }));
    const stale = { key: "stale", savedAt: at(-KEEP_FOR_MS - 1) };
    const undated = { key: "undated", savedAt: null };

    const forgotten = toForget([stale, ...kept, undated], NOW);

    expect(forgotten).toEqual(["stale", "answer-50", "answer-51", "answer-52", "undated"]);
  });

  it("forgets nothing within the bounds", () => {
    expect(toForget([{ key: "only", savedAt: at(-60_000) }], NOW)).toEqual([]);
  });
});

describe("stamped", () => {
  it("copies an answer with the instant it arrived", async () => {
    const original = new Response('{"feeds":[]}', {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });

    const copy = await stamped(original, new Date(NOW));

    expect(copy.status).toBe(200);
    expect(copy.headers.get("content-type")).toBe("application/json");
    expect(copy.headers.get(SAVED_AT_HEADER)).toBe("2026-11-30T10:00:00.000Z");
    await expect(copy.json()).resolves.toEqual({ feeds: [] });
  });

  it("uses the header the application reads", () => {
    expect(SAVED_AT_HEADER).toBe(APPLICATION_HEADER);
  });
});

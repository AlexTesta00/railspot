import {
  findConnections,
  findStationPath,
  findTrainRuns,
  getCoverage,
  getStation,
  getStationPlatforms,
  searchStations,
} from "@railspot/api-client";
import { beforeEach, describe, expect, it, vi } from "vitest";

import {
  connections,
  coverage,
  platforms,
  station,
  STATION_SEARCH_LIMIT,
  stationsNamed,
  trainRuns,
  walk,
} from "@/api/railspot";

vi.mock("@railspot/api-client", () => ({
  findConnections: vi.fn(),
  findStationPath: vi.fn(),
  findTrainRuns: vi.fn(),
  getCoverage: vi.fn(),
  getStation: vi.fn(),
  getStationPlatforms: vi.fn(),
  searchStations: vi.fn(),
}));

const calls = [
  findConnections,
  findStationPath,
  findTrainRuns,
  getCoverage,
  getStation,
  getStationPlatforms,
  searchStations,
].map((call) => vi.mocked(call));

describe("RailSpot API calls", () => {
  beforeEach(() => {
    for (const call of calls) {
      call.mockResolvedValue({ data: { ok: true }, error: undefined } as never);
    }
  });

  it("send the query of each flow and return the data", async () => {
    await expect(stationsNamed("rimini")).resolves.toEqual({ kind: "ok", data: { ok: true } });
    await station("rimini");
    await coverage("rimini");
    await platforms("rimini");
    await walk("rimini", "1", "3", true);
    await trainRuns("2612", "2026-12-01");
    await connections("2612", "2026-12-01", "rimini", 30);

    const signal = expect.any(AbortSignal) as AbortSignal;
    expect(searchStations).toHaveBeenCalledWith({
      query: { q: "rimini", limit: STATION_SEARCH_LIMIT },
      signal,
    });
    expect(getStation).toHaveBeenCalledWith({ path: { station_id: "rimini" }, signal });
    expect(getCoverage).toHaveBeenCalledWith({ query: { station: "rimini" }, signal });
    expect(getStationPlatforms).toHaveBeenCalledWith({ path: { station_id: "rimini" }, signal });
    expect(findStationPath).toHaveBeenCalledWith({
      path: { station_id: "rimini" },
      query: { from_track: "1", to_track: "3", step_free: true },
      signal,
    });
    expect(findTrainRuns).toHaveBeenCalledWith({
      query: { number: "2612", service_date: "2026-12-01" },
      signal,
    });
    expect(findConnections).toHaveBeenCalledWith({
      query: {
        number: "2612",
        service_date: "2026-12-01",
        station_id: "rimini",
        window_minutes: 30,
      },
      signal,
    });
  });
});

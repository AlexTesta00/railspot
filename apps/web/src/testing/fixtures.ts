/**
 * Synthetic API answers for the unit tests of the views.
 *
 * They follow the API contract (they are typed by the generated client) but describe no real
 * answer: names, tracks, times and lengths are made up for the tests.
 */
import type {
  CallModel,
  CoverageModel,
  LiveRunModel,
  ProvenanceModel,
  SourcedLiveRun,
  StationDetail,
  StationModel,
  StationPath,
  StationPlatforms,
  TrainRunList,
  TrainRunModel,
} from "@railspot/api-client";

export const OSM: ProvenanceModel = {
  source: "openstreetmap",
  retrieved_at: "2026-11-29T10:00:00Z",
  status: "observed",
};

export const OSM_CREDIT = {
  source: "openstreetmap",
  text: "© OpenStreetMap contributors",
  licence: "ODbL 1.0",
  licence_url: "https://opendatacommons.org/licenses/odbl/1-0/",
};

export function syntheticStation(id = "alfa", name = "Alfa Centrale"): StationModel {
  return {
    id,
    pilot: true,
    name: { value: name, provenance: OSM },
    location: { value: { lat: 45, lon: 9 }, provenance: OSM },
    identifiers: {
      osm: { value: "1", provenance: OSM },
      uic: { value: null, unknown_reason: "Not published." },
      rinf: { value: null, unknown_reason: "Not published." },
    },
  };
}

export const STATION: StationDetail = { station: syntheticStation(), attributions: [OSM_CREDIT] };

export const COVERAGE: CoverageModel = {
  as_of: "2026-11-29",
  entries: [
    {
      station: "alfa",
      dimension: "timetable",
      status: "integrated",
      sources: ["synthetic-timetable"],
      note: "Synthetic note.",
    },
    { station: "alfa", dimension: "realtime", status: "none", sources: [], note: "No source." },
  ],
};

export const PLATFORMS: StationPlatforms = {
  station_id: "alfa",
  platforms: {
    value: [
      {
        track: "10",
        origin: "platform-edge",
        axis: [],
        length_m: 250.4,
        platform_side: { value: "left", provenance: OSM },
        provenance: OSM,
      },
      {
        track: "2",
        origin: "platform-edge",
        axis: [],
        length_m: 300,
        platform_side: { value: null, unknown_reason: "Track not mapped." },
        provenance: OSM,
      },
    ],
    provenance: OSM,
  },
  attributions: [OSM_CREDIT],
};

export const WALK: StationPath = {
  station_id: "alfa",
  from_track: "2",
  to_track: "10",
  step_free: false,
  path: {
    value: { length_m: 182.6, stairs: 2, escalators: 0, lifts: 1, points: [] },
    provenance: OSM,
  },
  attributions: [OSM_CREDIT],
};

export const TIMETABLE: ProvenanceModel = {
  source: "synthetic-timetable",
  retrieved_at: "2026-11-30T06:00:00Z",
  status: "scheduled",
};

const NO_PLATFORM = { value: null, unknown_reason: "Platform assignment is not covered." };

function call(
  sequence: number,
  name: string,
  arrival: string | null,
  departure: string | null,
): CallModel {
  return {
    sequence,
    stop: { id: `S${String(sequence)}`, name, location: null },
    arrival,
    departure,
    platform: NO_PLATFORM,
  };
}

/** Live data, 90 seconds old: 5 minutes late from Alfa, Gamma skipped, nothing about Delta. */
const FRESH_RUN: LiveRunModel = {
  freshness: "fresh",
  age_s: 90,
  cancelled: false,
  calls: [
    {
      sequence: 1,
      state: "expected",
      arrival: null,
      departure: { expected: "2026-12-01T07:05:00Z", delay_s: 300, stated: true },
    },
    {
      sequence: 2,
      state: "expected",
      arrival: { expected: "2026-12-01T07:25:00Z", delay_s: 300, stated: false },
      departure: { expected: "2026-12-01T07:21:00Z", delay_s: 0, stated: true },
    },
    { sequence: 3, state: "skipped", arrival: null, departure: null },
    { sequence: 4, state: "no-data", arrival: null, departure: null },
  ],
};

export const FRESH_LIVE: SourcedLiveRun = {
  value: FRESH_RUN,
  provenance: {
    source: "synthetic-live",
    retrieved_at: "2026-12-01T07:01:00Z",
    observed_at: "2026-12-01T07:00:00Z",
    status: "observed",
  },
};

/** The fresh live data with some of their fields changed. */
export function liveWith(changes: Partial<LiveRunModel>): SourcedLiveRun {
  return { ...FRESH_LIVE, value: { ...FRESH_RUN, ...changes } };
}

export function syntheticRun(live: SourcedLiveRun = FRESH_LIVE): TrainRunModel {
  return {
    operator: "Synthetic Rail",
    numbers: ["90001"],
    service_date: "2026-12-01",
    mode: "rail",
    route: "S99",
    headsign: "Delta",
    provenance: TIMETABLE,
    calls: [
      call(1, "Alfa Centrale", null, "2026-12-01T07:00:00Z"),
      call(2, "Beta", "2026-12-01T07:20:00Z", "2026-12-01T07:21:00Z"),
      call(3, "Gamma", "2026-12-01T07:40:00Z", "2026-12-01T07:41:00Z"),
      call(4, "Delta", "2026-12-01T08:00:00Z", null),
    ],
    live,
  };
}

export const TIMETABLE_CREDIT = {
  source: "synthetic-timetable",
  text: "Synthetic timetable credit",
  licence: "CC BY 4.0",
  licence_url: "https://creativecommons.org/licenses/by/4.0/",
};

export function runList(runs: TrainRunModel[], covered = true): TrainRunList {
  return {
    number: "90001",
    service_date: "2026-12-01",
    runs,
    timetables: [
      {
        source: "synthetic-timetable",
        retrieved_at: "2026-11-30T06:00:00Z",
        first_service_date: "2026-11-01",
        last_service_date: covered ? "2026-12-12" : "2026-11-30",
        covers_service_date: covered,
      },
    ],
    attributions: [TIMETABLE_CREDIT],
  };
}

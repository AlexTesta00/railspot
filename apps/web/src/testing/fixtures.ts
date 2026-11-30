/**
 * Synthetic API answers for the unit tests of the views.
 *
 * They follow the API contract (they are typed by the generated client) but describe no real
 * answer: names, tracks, times and lengths are made up for the tests.
 */
import type {
  ArrivalConnectionsModel,
  CallModel,
  ConnectionList,
  ConnectionModel,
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
    value: {
      length_m: 182.6,
      stairs: 2,
      escalators: 0,
      lifts: 1,
      steps: [
        { kind: "walk", length_m: 22.6, incline: null, passage: null, tracks: ["2"] },
        { kind: "stairs", length_m: 8, incline: "down", passage: null, tracks: [] },
        { kind: "walk", length_m: 120, incline: null, passage: "underpass", tracks: [] },
        { kind: "lift", length_m: 0, incline: null, passage: null, tracks: [] },
        { kind: "walk", length_m: 32, incline: null, passage: null, tracks: ["10"] },
      ],
      points: [],
    },
    provenance: OSM,
  },
  check: {
    value: { length_m: 182.6, distance_m: 46, limit_m: 538, plausible: true },
    provenance: OSM,
  },
  attributions: [OSM_CREDIT],
};

/** A walk withheld as implausible, with the figures of Napoli Centrale 13 to 25 (Sprint 14). */
export const IMPLAUSIBLE_WALK = {
  ...WALK,
  path: {
    value: null,
    unknown_reason:
      "The map gives a walk of 3578 m between platforms 177 m apart, longer than the 932 m a " +
      "plausible walk may measure (3 times the distance plus 400 m): a connection is probably " +
      "missing from the map.",
  },
  check: {
    value: { length_m: 3578.4, distance_m: 177.2, limit_m: 931.6, plausible: false },
    provenance: OSM,
  },
} satisfies StationPath;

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

export const ENGINE: ProvenanceModel = {
  source: "railspot-geometric-engine",
  retrieved_at: "2026-12-01T07:01:00Z",
  status: "inferred",
};
const RUN = syntheticRun();
const SUMMARY = {
  operator: RUN.operator,
  numbers: RUN.numbers,
  service_date: RUN.service_date,
  mode: RUN.mode,
  route: RUN.route,
  headsign: RUN.headsign,
  provenance: RUN.provenance,
};
export const NO_LIVE = { value: null, unknown_reason: "No live source is configured." };

export function stopCall(changes: Partial<CallModel>): CallModel {
  return {
    sequence: 1,
    stop: { id: "S2", name: "Alfa Centrale", location: null },
    arrival: null,
    departure: null,
    platform: { value: null, unknown_reason: "Platform assignment is not covered." },
    ...changes,
  };
}

export function departure(
  number: string,
  time: string,
  changes: Partial<ConnectionModel> = {},
): ConnectionModel {
  return {
    run: { ...SUMMARY, numbers: [number], headsign: "Beta" },
    call: stopCall({ departure: time }),
    scheduled_window_s: 240,
    live: NO_LIVE,
    departure: { instant: time, basis: "scheduled" },
    window_s: 240,
    assessment: {
      value: {
        distance: { start_m: 0, end_m: 600.4 },
        walking_time: { lower_s: 0, upper_s: 656.6 },
        margin: { lower_s: -416.6, upper_s: 240 },
        state: "depends",
        platform_pairs: 4,
        unconnected_pairs: 0,
        implausible_pairs: 0,
      },
      provenance: ENGINE,
    },
    ...changes,
  };
}

export function arrival(changes: Partial<ArrivalConnectionsModel> = {}): ArrivalConnectionsModel {
  return {
    run: SUMMARY,
    call: stopCall({ sequence: 2, arrival: "2026-12-01T07:20:00Z" }),
    live: NO_LIVE,
    arrival: { instant: "2026-12-01T07:20:00Z", basis: "scheduled" },
    connections: [],
    ...changes,
  };
}

export function connectionAnswer(arrivals: ArrivalConnectionsModel[]): ConnectionList {
  return {
    number: "90001",
    service_date: "2026-12-01",
    station_id: "alfa",
    window_minutes: 60,
    notice: "On schedule only: synthetic notice.",
    walking_speeds: {
      value: { slow_m_s: 0.9144, fast_m_s: 1.2192 },
      provenance: {
        source: "fhwa-mutcd",
        retrieved_at: "2026-11-29T20:35:00Z",
        status: "observed",
      },
    },
    arrivals,
    timetables: [],
    attributions: [TIMETABLE_CREDIT],
  };
}

/** 25 minutes late at Alfa Centrale: one connection broken, one cancelled, one kept on schedule, one reached. */
export const LIVE_ARRIVAL = arrival({
  live: { ...FRESH_LIVE, value: { freshness: "fresh", age_s: 60, cancelled: false, call: null } },
  arrival: { instant: "2026-12-01T07:45:00Z", basis: "live" },
  connections: [
    departure("90003", "2026-12-01T07:24:00Z", {
      departure: { instant: "2026-12-01T07:31:00Z", basis: "live" },
      window_s: -840,
      assessment: {
        value: {
          distance: { start_m: 0, end_m: 600.4 },
          walking_time: { lower_s: 0, upper_s: 656.6 },
          margin: { lower_s: -1496.6, upper_s: -840 },
          state: "too-short",
          platform_pairs: 4,
          unconnected_pairs: 0,
          implausible_pairs: 0,
        },
        provenance: ENGINE,
      },
    }),
    departure("90009", "2026-12-01T07:20:30Z", {
      live: {
        ...FRESH_LIVE,
        value: { freshness: "fresh", age_s: 60, cancelled: true, call: null },
      },
      departure: { instant: null, basis: "live" },
      scheduled_window_s: 30,
      window_s: null,
      assessment: { value: null, unknown_reason: "No connection: the live data cancel this run." },
    }),
    departure("90005", "2026-12-01T07:50:00Z", { scheduled_window_s: 1800, window_s: 300 }),
    departure("90007", "2026-12-01T08:40:00Z", {
      scheduled_window_s: 4800,
      window_s: 3300,
      assessment: {
        value: {
          distance: { start_m: 0, end_m: 600.4 },
          walking_time: { lower_s: 0, upper_s: 656.6 },
          margin: { lower_s: 2643.4, upper_s: 3300 },
          state: "fits",
          platform_pairs: 4,
          unconnected_pairs: 2,
          implausible_pairs: 3,
        },
        provenance: ENGINE,
      },
    }),
  ],
});

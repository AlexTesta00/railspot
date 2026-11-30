/**
 * Synthetic API answers for the unit tests of the views.
 *
 * They follow the API contract (they are typed by the generated client) but describe no real
 * answer: names, tracks, times and lengths are made up for the tests.
 */
import type {
  CoverageModel,
  ProvenanceModel,
  StationDetail,
  StationModel,
  StationPath,
  StationPlatforms,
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

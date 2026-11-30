/**
 * The calls of the RailSpot API the passenger flows make, each bounded in time and mapped to an
 * {@link ApiResult}. Views use these functions, never the generated client directly.
 */
import {
  findConnections,
  findStationPath,
  findTrainRuns,
  getCoverage,
  getStation,
  getStationPlatforms,
  searchStations,
  type ConnectionList,
  type CoverageModel,
  type StationDetail,
  type StationList,
  type StationPath,
  type StationPlatforms,
  type TrainRunList,
} from "@railspot/api-client";

import { settle, type ApiResult } from "@/api/results";

/** Largest number of stations a search lists. */
export const STATION_SEARCH_LIMIT = 20;

/** Stations whose name contains `text`. */
export function stationsNamed(text: string): Promise<ApiResult<StationList>> {
  return settle((signal) =>
    searchStations({ query: { q: text, limit: STATION_SEARCH_LIMIT }, signal }),
  );
}

/** One station of the catalogue. */
export function station(stationId: string): Promise<ApiResult<StationDetail>> {
  return settle((signal) => getStation({ path: { station_id: stationId }, signal }));
}

/** What RailSpot covers at a station, per data dimension. */
export function coverage(stationId: string): Promise<ApiResult<CoverageModel>> {
  return settle((signal) => getCoverage({ query: { station: stationId }, signal }));
}

/** The platforms of a station, from its OpenStreetMap layout. */
export function platforms(stationId: string): Promise<ApiResult<StationPlatforms>> {
  return settle((signal) => getStationPlatforms({ path: { station_id: stationId }, signal }));
}

/** The walk between two platforms of a station. */
export function walk(
  stationId: string,
  fromTrack: string,
  toTrack: string,
  stepFree: boolean,
): Promise<ApiResult<StationPath>> {
  return settle((signal) =>
    findStationPath({
      path: { station_id: stationId },
      query: { from_track: fromTrack, to_track: toTrack, step_free: stepFree },
      signal,
    }),
  );
}

/** The runs of a public train number on a service date (`YYYY-MM-DD`). */
export function trainRuns(number: string, serviceDate: string): Promise<ApiResult<TrainRunList>> {
  return settle((signal) =>
    findTrainRuns({ query: { number, service_date: serviceDate }, signal }),
  );
}

/** The departures that follow each arrival of a train at a station, within a window. */
export function connections(
  number: string,
  serviceDate: string,
  stationId: string,
  windowMinutes: number,
): Promise<ApiResult<ConnectionList>> {
  return settle((signal) =>
    findConnections({
      query: {
        number,
        service_date: serviceDate,
        station_id: stationId,
        window_minutes: windowMinutes,
      },
      signal,
    }),
  );
}

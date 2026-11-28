/**
 * Public entry point of the RailSpot API client.
 *
 * Everything under `./generated` is produced by `pnpm api:generate` from apps/api/openapi.json and
 * must never be edited by hand: change the API, regenerate, and commit both together.
 */
export * from "./generated";
export { client } from "./generated/client.gen";

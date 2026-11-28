import { defineConfig } from "@hey-api/openapi-ts";

/**
 * Generation settings shared by `pnpm generate` and the drift test (src/generated.spec.ts).
 * The input is the contract committed by the API (apps/api/openapi.json, ADR-0004).
 */
export const generatorConfig = {
  input: "../../apps/api/openapi.json",
  plugins: ["@hey-api/client-fetch", "@hey-api/typescript", "@hey-api/sdk"],
} as const;

export default defineConfig({
  ...generatorConfig,
  output: { path: "src/generated" },
  // Never write error log files into the repository.
  logs: { file: false },
});

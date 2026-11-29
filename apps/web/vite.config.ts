import { fileURLToPath } from "node:url";

import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";

import { thirdPartyNotices } from "./build/third-party-notices.ts";

// The dev and preview servers proxy API calls so that the browser always talks to its own
// origin, exactly as behind the production reverse proxy (no CORS configuration needed).
const apiTarget = process.env.RAILSPOT_API_URL ?? "http://127.0.0.1:8000";
const proxy = { "/api": apiTarget, "/health": apiTarget };

export default defineConfig({
  plugins: [
    vue(),
    // The API client runtime is generated into packages/api-client by @hey-api/openapi-ts.
    thirdPartyNotices([
      fileURLToPath(
        new URL("../../packages/api-client/node_modules/@hey-api/openapi-ts", import.meta.url),
      ),
    ]),
  ],
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  define: {
    // vue-i18n compile-time flags: Composition API only and JIT message compilation, which does
    // not evaluate code at runtime and therefore works under a strict Content Security Policy.
    __VUE_I18N_FULL_INSTALL__: true,
    __VUE_I18N_LEGACY_API__: false,
    __INTLIFY_DROP_MESSAGE_COMPILER__: false,
    __INTLIFY_PROD_DEVTOOLS__: false,
  },
  server: { host: "127.0.0.1", port: 5173, strictPort: true, proxy },
  preview: { host: "127.0.0.1", port: 4173, strictPort: true, proxy },
  test: {
    environment: "jsdom",
    include: ["src/**/*.spec.ts", "build/**/*.spec.ts"],
    restoreMocks: true,
    // Transform vue-i18n through Vite like in production builds, so that the `define` flags
    // above also apply in tests (externalized dependencies would silently use legacy mode).
    server: { deps: { inline: ["vue-i18n", /@intlify\//] } },
    coverage: {
      provider: "v8",
      include: ["src/**/*.{ts,vue}"],
      // Bootstrap wiring only; it is exercised by the end-to-end tests.
      exclude: ["src/main.ts"],
      reporter: ["text", "lcov"],
      reportsDirectory: "coverage",
      // Initial frontend quality gate (ADR-0006).
      thresholds: { lines: 75, functions: 75, branches: 75, statements: 75 },
    },
  },
});

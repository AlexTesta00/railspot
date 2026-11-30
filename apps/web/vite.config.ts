import { fileURLToPath } from "node:url";

import tokens from "@railspot/design-tokens/tokens.json" with { type: "json" };
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";

import { thirdPartyNotices } from "./build/third-party-notices.ts";
import { webAppManifestPlugin } from "./build/web-app-manifest.ts";
import messages from "./src/locales/it.json" with { type: "json" };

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
    // The installable application (ADR-0023): texts from the catalogue, colours from the tokens.
    webAppManifestPlugin({
      name: messages.app.name,
      description: messages.home.tagline,
      color: tokens.color.night.$value.hex,
    }),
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
  build: {
    rolldownOptions: {
      // The service worker is a second entry, served at the root under a fixed name so that its
      // scope is the whole application (ADR-0023).
      input: {
        main: fileURLToPath(new URL("./index.html", import.meta.url)),
        sw: fileURLToPath(new URL("./src/offline/sw.ts", import.meta.url)),
      },
      output: {
        entryFileNames: (chunk) => (chunk.name === "sw" ? "sw.js" : "assets/[name]-[hash].js"),
      },
    },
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
      // Bootstrap and service-worker wiring only; the end-to-end tests exercise them.
      exclude: ["src/main.ts", "src/offline/sw.ts"],
      reporter: ["text", "lcov"],
      reportsDirectory: "coverage",
      // Initial frontend quality gate (ADR-0006).
      thresholds: { lines: 75, functions: 75, branches: 75, statements: 75 },
    },
  },
});

import path from "node:path";

import { defineConfig, devices } from "@playwright/test";

const isCI = Boolean(process.env.CI);
const repositoryRoot = path.resolve(import.meta.dirname, "../..");
const apiOrigin = "http://127.0.0.1:8000";
const webOrigin = "http://127.0.0.1:4173";

/** Release version the API under test reports, asserted by the specs. */
export const E2E_RELEASE_VERSION = "0.0.0-e2e";

/**
 * End-to-end tests run the production web build (`vite preview`, which proxies /health and /api)
 * against the real API process. Build the web app first: `pnpm test:e2e` does it for you.
 */
export default defineConfig({
  testDir: "./specs",
  outputDir: "./test-results",
  fullyParallel: true,
  forbidOnly: isCI,
  // No retries: a flaky test is a defect to fix, not to hide.
  retries: 0,
  reporter: [
    [isCI ? "github" : "list"],
    ["html", { open: "never", outputFolder: "playwright-report" }],
  ],
  use: {
    baseURL: webOrigin,
    locale: "it-IT",
    timezoneId: "Europe/Rome",
    trace: "retain-on-failure",
    // The flows answer from synthetic routes of the page, which a service worker would bypass;
    // the offline spec allows it (ADR-0023).
    serviceWorkers: "block",
  },
  projects: [
    { name: "desktop-chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile-chromium", use: { ...devices["Pixel 7"] } },
  ],
  webServer: [
    {
      name: "api",
      command:
        "uv run uvicorn railspot_api.main:app_factory --factory --host 127.0.0.1 --port 8000",
      cwd: repositoryRoot,
      url: `${apiOrigin}/health`,
      env: { RAILSPOT_ENVIRONMENT: "test", RAILSPOT_RELEASE_VERSION: E2E_RELEASE_VERSION },
      reuseExistingServer: !isCI,
      timeout: 120_000,
    },
    {
      name: "web",
      command: "pnpm --filter @railspot/web run preview",
      cwd: repositoryRoot,
      url: webOrigin,
      reuseExistingServer: !isCI,
      timeout: 120_000,
    },
  ],
});

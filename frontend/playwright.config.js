import { defineConfig, devices } from "@playwright/test";

const PORT = 5174;

/**
 * Smoke + screenshot capture against the running Django backend (127.0.0.1:8000, demo data).
 * Screenshots land in e2e/screenshots/ (git-ignored) for visual review.
 */
export default defineConfig({
  testDir: "./e2e",
  outputDir: "./e2e/.results",
  workers: 1,
  timeout: 120_000,
  reporter: "list",
  use: {
    baseURL: `http://localhost:${PORT}`,
    locale: "fr-FR",
    trace: "off",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: `npm run dev -- --port ${PORT} --strictPort --bypass-lock`,
    url: `http://localhost:${PORT}`,
    reuseExistingServer: true,
    timeout: 120_000,
  },
});

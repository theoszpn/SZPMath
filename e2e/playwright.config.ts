import { defineConfig, devices } from "@playwright/test";

// The web tests use the preview server of this checkout. Another checkout may already hold the
// default port: set SZP_ORIGIN (for example http://localhost:4273) to run on another one.
const origin = process.env.SZP_ORIGIN ?? "http://localhost:4173";

export default defineConfig({
  testDir: "./tests",
  timeout: 120_000,
  workers: 1,
  reporter: [["list"]],
  outputDir: "./test-results",
  projects: [
    { name: "desktop", testMatch: /desktop\..*\.spec\.ts/ },
    { name: "web-chromium", testMatch: /web\..*\.spec\.ts/, use: { ...devices["Desktop Chrome"] } },
    { name: "web-webkit", testMatch: /web\..*\.spec\.ts/, use: { ...devices["Desktop Safari"] } },
  ],
  webServer: {
    command: `npx vite preview --port ${new URL(origin).port} --strictPort`,
    cwd: "../app",
    url: origin,
    reuseExistingServer: true,
    timeout: 60_000,
  },
});

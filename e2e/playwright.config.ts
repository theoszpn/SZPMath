import { defineConfig, devices } from "@playwright/test";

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
    command: "npm run preview -w app",
    cwd: "..",
    url: "http://localhost:4173",
    reuseExistingServer: true,
    timeout: 60_000,
  },
});

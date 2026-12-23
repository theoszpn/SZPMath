import { defineConfig, devices } from "@playwright/test";
import { seenAt } from "./tests/storage";

// The web tests use the preview server of this checkout. Another checkout may already hold the
// default port: set SZP_ORIGIN (for example http://localhost:4273) to run on another one.
const origin = process.env.SZP_ORIGIN ?? "http://localhost:4173";
// Every web test starts with the welcome already seen; web.welcome.spec.ts and web.tour.spec.ts start from nothing.
const storageState = seenAt(origin);

export default defineConfig({
  testDir: "./tests",
  timeout: 120_000,
  workers: 1,
  // On CI a failed test becomes an annotation of the job (readable without opening the log),
  // and a test that fails once is tried again: a shared runner is slower and less even than a desk machine.
  reporter: process.env.CI ? [["list"], ["github"]] : [["list"]],
  retries: process.env.CI ? 2 : 0,
  outputDir: "./test-results",
  projects: [
    { name: "desktop", testMatch: /desktop\..*\.spec\.ts/ },
    { name: "web-chromium", testMatch: /web\..*\.spec\.ts/, use: { ...devices["Desktop Chrome"], storageState } },
    { name: "web-webkit", testMatch: /web\..*\.spec\.ts/, use: { ...devices["Desktop Safari"], storageState } },
  ],
  webServer: {
    command: `npx vite preview --port ${new URL(origin).port} --strictPort`,
    cwd: "../app",
    url: origin,
    reuseExistingServer: true,
    timeout: 60_000,
  },
});

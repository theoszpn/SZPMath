// The PACKAGED app, with every external request refused, starts the engine from its own
// bundle and answers a request. This is the standing offline check of the desktop build.
import { _electron as electron, expect, test } from "@playwright/test";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { engineReady, previewRoundTrip } from "./flow";

const here = path.dirname(fileURLToPath(import.meta.url));
const release = path.resolve(here, "../../desktop/release");
const executable =
  process.platform === "win32"
    ? path.join(release, "win-unpacked", "SZPMath.exe")
    : path.join(release, process.arch === "arm64" ? "mac-arm64" : "mac", "SZPMath.app/Contents/MacOS/SZPMath");

test("packaged app works offline from bundled assets", async () => {
  expect(existsSync(executable), `packaged app not found at ${executable}`).toBe(true);
  const started = Date.now();
  const app = await electron.launch({ executablePath: executable });
  const page = await app.firstWindow();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  const readyMs = await engineReady(page);
  const launchToReadyMs = Date.now() - started;
  await previewRoundTrip(page);

  const external = await app.evaluate(() => (globalThis as Record<string, unknown>)["__szpExternalRequests"]);
  expect(external, "the app must not attempt any external request").toEqual([]);
  expect(readyMs).toBeLessThanOrEqual(10_000);

  mkdirSync(path.resolve(here, "../measurements"), { recursive: true });
  writeFileSync(path.resolve(here, "../measurements/desktop.json"), JSON.stringify({ readyMs, launchToReadyMs, platform: process.platform }, null, 2));
  await app.close();
});

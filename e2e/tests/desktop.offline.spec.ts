// Acceptance for milestone 1 (b), (c), (d): the PACKAGED app, with every external
// request refused, loads the engine from its own bundle and solves a system.
import { _electron as electron, expect, test } from "@playwright/test";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { solveAndInspect } from "./flow";

const here = path.dirname(fileURLToPath(import.meta.url));
const release = path.resolve(here, "../../desktop/release");
const executable =
  process.platform === "win32"
    ? path.join(release, "win-unpacked", "SZPMath.exe")
    : path.join(release, process.arch === "arm64" ? "mac-arm64" : "mac", "SZPMath.app/Contents/MacOS/SZPMath");

test("packaged app solves offline from bundled assets", async () => {
  expect(existsSync(executable), `packaged app not found at ${executable}`).toBe(true);
  const started = Date.now();
  const app = await electron.launch({ executablePath: executable });
  const page = await app.firstWindow();
  const measurements = await solveAndInspect(page);
  const launchToReadyMs = Date.now() - started;

  const external = await app.evaluate(() => (globalThis as Record<string, unknown>)["__szpExternalRequests"]);
  expect(external, "the app must not attempt any external request").toEqual([]);

  expect(measurements.readyMs).toBeLessThanOrEqual(20_000);
  mkdirSync(path.resolve(here, "../measurements"), { recursive: true });
  writeFileSync(
    path.resolve(here, "../measurements/m1-desktop.json"),
    JSON.stringify({ ...measurements, launchToReadyMs, platform: process.platform }, null, 2),
  );
  await page.screenshot({ path: path.resolve(here, "../measurements/m1-desktop.png") });
  await app.close();
});

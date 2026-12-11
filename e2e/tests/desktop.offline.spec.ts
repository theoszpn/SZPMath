// The PACKAGED app, with every external request refused, starts the engine from its own
// bundle and answers a request. This is the standing offline check of the desktop build.
import { _electron as electron, expect, test } from "@playwright/test";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { engineReady, previewRoundTrip, solveGaussExample } from "./flow";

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

  // A real page: solved, then exported through the shell's save dialogs (answered here in place of the user).
  const solveMs = await solveGaussExample(page);
  const measurements = path.resolve(here, "../measurements");
  mkdirSync(measurements, { recursive: true });
  for (const [format, item, magic] of [["pdf", "Document PDF", "%PDF"], ["png", "Image PNG", "\x89PNG"]] as const) {
    const target = path.join(measurements, `export.${format}`);
    rmSync(target, { force: true });
    await app.evaluate(({ dialog }, filePath) => {
      dialog.showSaveDialog = (async () => ({ canceled: false, filePath })) as typeof dialog.showSaveDialog;
    }, target);
    await page.getByRole("button", { name: "Exporter" }).click();
    await page.getByRole("button", { name: item }).click();
    await expect.poll(() => existsSync(target), { timeout: 30_000 }).toBe(true);
    const file = readFileSync(target);
    expect(file.subarray(0, 4).toString("latin1")).toBe(magic);
    expect(file.length).toBeGreaterThan(10_000);
  }

  const external = await app.evaluate(() => (globalThis as Record<string, unknown>)["__szpExternalRequests"]);
  expect(external, "the app must not attempt any external request").toEqual([]);
  expect(readyMs).toBeLessThanOrEqual(10_000);

  writeFileSync(path.resolve(here, "../measurements/desktop.json"), JSON.stringify({ readyMs, launchToReadyMs, solveMs, platform: process.platform }, null, 2));
  await app.close();
});

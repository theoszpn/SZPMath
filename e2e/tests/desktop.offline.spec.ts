// The PACKAGED app, with every external request refused, starts the engine from its own
// bundle and answers a request. This is the standing offline check of the desktop build.
import { _electron as electron, expect, test, type ElectronApplication } from "@playwright/test";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { skipWelcome, engineReady, previewRoundTrip, solveGaussExample } from "./flow";

const here = path.dirname(fileURLToPath(import.meta.url));
const release = path.resolve(here, "../../desktop/release");
const executable =
  process.platform === "win32"
    ? path.join(release, "win-unpacked", "SZPMath.exe")
    : path.join(release, process.arch === "arm64" ? "mac-arm64" : "mac", "SZPMath.app/Contents/MacOS/SZPMath");

const UPDATE_FEED = "https://api.github.com/repos/theoszpn/SZPMath/releases/latest";
const requests = (app: ElectronApplication, name: "__szpExternalRequests" | "__szpUpdateRequests") =>
  app.evaluate((_electron, key) => (globalThis as Record<string, unknown>)[key], name) as Promise<string[]>;

test("packaged app works offline from bundled assets", async () => {
  expect(existsSync(executable), `packaged app not found at ${executable}`).toBe(true);
  const started = Date.now();
  // A profile of its own, as a first launch: the user's own data and settings are never touched.
  const profile = realpathSync(mkdtempSync(path.join(os.tmpdir(), "szpmath-offline-")));
  const app = await electron.launch({ executablePath: executable, args: [`--user-data-dir=${profile}`] });
  const page = await app.firstWindow();
  await expect(page.getByTestId("welcome")).toBeVisible();
  await skipWelcome(page);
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
  // The one request the shell lets through is the update check (SPEC §8.11): one address, once per launch at most.
  const updates = (await app.evaluate(() => (globalThis as Record<string, unknown>)["__szpUpdateRequests"])) as string[];
  expect(updates.length).toBeLessThanOrEqual(1);
  for (const url of updates) expect(url).toBe(UPDATE_FEED);
  expect(readyMs).toBeLessThanOrEqual(10_000);

  writeFileSync(path.resolve(here, "../measurements/desktop.json"), JSON.stringify({ readyMs, launchToReadyMs, solveMs, platform: process.platform }, null, 2));
  await app.close();
});

// The update check, on a profile of its own so that the result does not depend on earlier runs:
// a first launch asks GitHub once, at the one address allowed, and nothing else leaves the app;
// with the setting turned off, the next launch asks nothing. Whether GitHub answers does not
// matter here (the notice itself is tested in web.finish.spec.ts): offline, the check is silent.
test("the update check is the only request, made once, and the setting turns it off", async () => {
  // The real path: on macOS the temporary folder is reached through a link, and the app reports the target.
  const profile = realpathSync(mkdtempSync(path.join(os.tmpdir(), "szpmath-update-")));
  const launch = async () => {
    const app = await electron.launch({ executablePath: executable, args: [`--user-data-dir=${profile}`] });
    const page = await app.firstWindow();
    await skipWelcome(page);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    expect(await app.evaluate(({ app: shell }) => shell.getPath("userData"))).toBe(profile);
    return { app, page };
  };

  const first = await launch();
  await expect.poll(() => requests(first.app, "__szpUpdateRequests"), { timeout: 15_000 }).toEqual([UPDATE_FEED]);
  // Asking again in the same launch sends nothing more.
  await first.page.evaluate(() => (window as unknown as { szpmathDesktop: { latestVersion: () => Promise<string | null> } }).szpmathDesktop.latestVersion());
  expect(await requests(first.app, "__szpUpdateRequests")).toEqual([UPDATE_FEED]);
  expect(await requests(first.app, "__szpExternalRequests")).toEqual([]);
  // The page itself cannot reach the address: only the shell can.
  const fromPage = await first.page.evaluate((url) => fetch(url).then(() => "sent", () => "refused"), UPDATE_FEED);
  expect(fromPage).toBe("refused");

  // Turn the setting off, with a check long overdue.
  await first.page.goto("app://szpmath/index.html#/reglages");
  const toggle = first.page.getByRole("switch", { name: "Signaler les nouvelles versions" });
  await toggle.click();
  await expect(toggle).not.toBeChecked();
  await first.page.evaluate(() => {
    const stored = JSON.parse(localStorage.getItem("szpmath")!) as { state: Record<string, unknown> };
    stored.state["updateCheckedAt"] = 0;
    localStorage.setItem("szpmath", JSON.stringify(stored));
  });
  await first.app.close();

  const second = await launch();
  await engineReady(second.page);
  expect(await requests(second.app, "__szpUpdateRequests")).toEqual([]);
  expect(await requests(second.app, "__szpExternalRequests")).toEqual([]);
  await second.app.close();
  rmSync(profile, { recursive: true, force: true });
});

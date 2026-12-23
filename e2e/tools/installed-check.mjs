// Checks the first start of an installed SZPMath (SPEC §8.12, §8.13), on profiles of its own so that
// the user's data is never touched: (1) with a copy of an existing profile, the welcome shows once
// and every other stored setting is kept; (2) with an empty profile, the welcome shows, finishing
// it starts the tour, and the next start shows neither.
// Usage: node e2e/tools/installed-check.mjs <path to SZPMath.exe> [profile to copy] [capture dir]
import { _electron as electron } from "@playwright/test";
import { cpSync, existsSync, mkdirSync, mkdtempSync, realpathSync, rmSync } from "node:fs";
import os from "node:os";
import path from "node:path";

const [executable, existing, shots] = process.argv.slice(2);
if (!executable || !existsSync(executable)) throw new Error("give the path of the installed SZPMath executable");
if (shots) mkdirSync(shots, { recursive: true });
const results = [];
const check = (name, ok, detail = "") => {
  results.push(ok);
  console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail ? `: ${detail}` : ""}`);
};
const stored = (page) => page.evaluate(() => JSON.parse(localStorage.getItem("szpmath") ?? "{}").state ?? {});
const launch = async (profile) => {
  const app = await electron.launch({ executablePath: executable, args: [`--user-data-dir=${profile}`] });
  const page = await app.firstWindow();
  await page.locator('[data-testid="welcome"], main h1').first().waitFor({ timeout: 60_000 });
  return { app, page };
};
const temp = (name) => realpathSync(mkdtempSync(path.join(os.tmpdir(), `szpmath-${name}-`)));

if (existing) {
  const profile = temp("upgrade");
  cpSync(existing, profile, { recursive: true });
  let { app, page } = await launch(profile);
  const before = await stored(page);
  check("an existing profile meets the welcome", (await page.getByTestId("welcome").count()) === 1, `stored before: ${Object.keys(before).length} keys, welcomeSeen ${JSON.stringify(before.welcomeSeen)}`);
  check("the window carries the application's name", (await page.title()) === "SZPMath", await page.title());
  if (shots) await page.screenshot({ path: path.join(shots, "installed-upgrade-welcome.png") });
  await page.getByTestId("welcome-skip").click();
  const after = await stored(page);
  const { welcomeSeen: _a, ...restBefore } = before;
  const { welcomeSeen: seen, ...restAfter } = after;
  // The update check of this start may have written its own fields meanwhile (SPEC §8.11).
  const changed = Object.keys({ ...restBefore, ...restAfter }).filter((key) => !key.startsWith("update") && JSON.stringify(restBefore[key]) !== JSON.stringify(restAfter[key]));
  check("skipping stores welcomeSeen and no other setting changes", seen === true && changed.length === 0, `changed: [${changed.join(", ")}]; theme ${after.theme}, ${(after.favourites ?? []).length} favourites, ${(after.recents ?? []).length} recents`);
  await app.close();
  ({ app, page } = await launch(profile));
  const again = await stored(page);
  check("the next start does not show the welcome, and the settings are the same", (await page.getByTestId("welcome").count()) === 0 && Object.keys(after).every((key) => key.startsWith("update") || JSON.stringify(again[key]) === JSON.stringify(after[key])));
  await app.close();
  rmSync(profile, { recursive: true, force: true });
}

{
  const profile = temp("fresh");
  let { app, page } = await launch(profile);
  check("a fresh profile meets the welcome", (await page.getByTestId("welcome").count()) === 1);
  check("the desktop app has the update step", (await page.getByTestId("welcome").innerText()).includes("sur 4"));
  if (shots) await page.screenshot({ path: path.join(shots, "installed-fresh-welcome.png") });
  await page.getByTestId("welcome-theme-dark").click();
  for (let i = 0; i < 3; i++) await page.getByTestId("welcome-next").click();
  await page.getByTestId("welcome-finish").click();
  await page.locator('[data-tour-step="value"]').waitFor({ timeout: 90_000 });
  check("finishing starts the guided tour on a solved example", true);
  if (shots) await page.screenshot({ path: path.join(shots, "installed-fresh-tour.png") });
  await page.keyboard.press("Escape");
  await page.locator('[data-testid="tour"]').waitFor({ state: "detached" });
  const state = await stored(page);
  check("the choice and the welcome are stored", state.welcomeSeen === true && state.theme === "dark");
  const external = await app.evaluate(() => globalThis.__szpExternalRequests);
  check("no external request was attempted", Array.isArray(external) && external.length === 0, JSON.stringify(external));
  await app.close();
  ({ app, page } = await launch(profile));
  check("the next start shows neither the welcome nor the tour", (await page.getByTestId("welcome").count()) === 0 && (await page.getByTestId("tour").count()) === 0 && (await page.locator("html").getAttribute("data-theme")) === "dark");
  await app.close();
  rmSync(profile, { recursive: true, force: true });
}

console.log(`${results.filter(Boolean).length}/${results.length} checks passed`);
process.exit(results.every(Boolean) ? 0 : 1);

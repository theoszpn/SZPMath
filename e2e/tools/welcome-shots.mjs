// Captures the welcome of the first launch (SPEC §8.12): every step, in both themes, as the desktop
// app shows it (with the update step).
// Usage: node e2e/tools/welcome-shots.mjs <dir> [WxH]   (needs the preview server; SZP_ORIGIN as for the tests)
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import path from "node:path";

const origin = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const dir = path.resolve(process.argv[2] ?? "docs/welcome");
const [width, height] = (process.argv[3] ?? "1280x760").split("x").map(Number);
mkdirSync(dir, { recursive: true });
const browser = await chromium.launch();
let count = 0;

for (const theme of ["light", "dark"]) {
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
  // A first launch: nothing says the welcome was seen.
  await context.addInitScript((value) => {
    if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value);
    window.szpmathDesktop = { platform: "capture", latestVersion: async () => null, openReleases: async () => undefined };
  }, JSON.stringify({ state: { theme }, version: 1 }));
  const page = await context.newPage();
  await page.goto(origin);
  for (const [i, id] of ["theme", "notation", "rounding", "update"].entries()) {
    await page.getByTestId(`welcome-step-${id}`).waitFor();
    await page.waitForTimeout(350);
    await page.screenshot({ path: path.join(dir, `${i + 1}-${id}-${theme}.png`) });
    count += 1;
    if (id !== "update") await page.getByTestId("welcome-next").click();
  }
  await context.close();
}
await browser.close();
console.log(`${count} captures in ${dir}`);

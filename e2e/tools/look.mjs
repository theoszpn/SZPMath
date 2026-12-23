// Captures a solver page with one of its examples solved, as the window shows it, for visual review.
// Usage: node e2e/tools/look.mjs <out-dir> <name>=<route without leading slash>[!<example number>][@dark][@rail][@WxH][@step:<n>][@unpinned][@tall] ...
//   @tall grows the window until the whole explanation shows.
//   @step:4 scrolls the fourth numbered step to the top of the explanation before the capture.
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import path from "node:path";

const [outDir, ...shots] = process.argv.slice(2);
mkdirSync(outDir, { recursive: true });
const origin = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const browser = await chromium.launch();
for (const spec of shots) {
  const [name, rest] = spec.split("=");
  const [target, ...flags] = rest.split("@");
  const [route, example] = target.split("!");
  const size = flags.find((f) => /^\d+x\d+$/.test(f)) ?? "1280x680";
  const [width, height] = size.split("x").map(Number);
  const step = flags.find((f) => f.startsWith("step"))?.split(":")[1];
  const context = await browser.newContext({ viewport: { width, height } });
  const state = { state: { welcomeSeen: true, theme: flags.includes("dark") ? "dark" : "light", sidebarOpen: !flags.includes("rail"), pinGraph: !flags.includes("unpinned") }, version: 1 };
  await context.addInitScript((value) => {
    if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value);
  }, JSON.stringify(state));
  const page = await context.newPage();
  page.on("pageerror", (error) => console.log(`[${name}] page error: ${error.message}`));
  page.on("console", (message) => message.type() === "error" && console.log(`[${name}] console: ${message.text()}`));
  await page.goto(`${origin}/#/${route.replace(/^\//, "")}`);
  await page.waitForSelector('html[data-engine="ready"]', { timeout: 90_000 });
  if (example) {
    await page.getByRole("button", { name: "Exemples", exact: true }).click();
    await page.getByRole("dialog", { name: "Exemples" }).getByRole("button").nth(Number(example) - 1).click();
    await page.getByTestId("explanation").waitFor({ timeout: 30_000 });
  }
  await page.waitForTimeout(900);
  if (step) {
    await page.evaluate((n) => {
      const steps = [...document.querySelectorAll('[data-testid="explanation"] section[data-step]')];
      steps[Number(n) - 1]?.scrollIntoView({ block: "start" });
    }, step);
    await page.waitForTimeout(400);
  }
  if (flags.includes("tall")) {
    const extra = await page.evaluate(() => Math.max(0, ...[...document.querySelectorAll("*")].map((el) => (getComputedStyle(el).overflowY === "auto" ? el.scrollHeight - el.clientHeight : 0))));
    await page.setViewportSize({ width, height: Math.min(height + extra, 9000) });
    await page.waitForTimeout(300);
  }
  await page.screenshot({ path: path.join(outDir, `${name}.png`) });
  await context.close();
}
await browser.close();

// Takes screenshots of the running web build for visual review.
// Usage: node e2e/tools/shot.mjs <out-dir> <name>=<route without leading slash>[@dark][@rail][@WxH][@full][@slow] ...
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import path from "node:path";

const [outDir, ...shots] = process.argv.slice(2);
mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch();
for (const spec of shots) {
  const [name, rest] = spec.split("=");
  const [route, ...flags] = rest.split("@");
  const size = flags.find((f) => /^\d+x\d+$/.test(f)) ?? "1440x900";
  const [width, height] = size.split("x").map(Number);
  const context = await browser.newContext({ viewport: { width, height } });
  const state = { state: { welcomeSeen: true, theme: flags.includes("dark") ? "dark" : "light", sidebarOpen: !flags.includes("rail") }, version: 1 };
  await context.addInitScript((value) => {
    if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value);
  }, JSON.stringify(state));
  const page = await context.newPage();
  page.on("pageerror", (error) => console.log(`[${name}] page error: ${error.message}`));
  page.on("console", (message) => message.type() === "error" && console.log(`[${name}] console: ${message.text()}`));
  await page.goto(`${process.env.SZP_ORIGIN ?? "http://localhost:4173"}/#/${route.replace(/^\//, "")}`);
  await page.waitForTimeout(flags.includes("slow") ? 4000 : 1800);
  await page.screenshot({ path: path.join(outDir, `${name}.png`), fullPage: flags.includes("full") });
  await context.close();
}
await browser.close();

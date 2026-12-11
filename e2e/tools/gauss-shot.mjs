// Visual review of the Gauss page: solves an example and captures the page.
// Usage: node e2e/tools/gauss-shot.mjs <out-dir> [example index] [theme] [display] [inspect]
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import path from "node:path";
const [out, index = "0", theme = "light", display = "matrix", inspect = ""] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 1440, height: 1500 } });
await context.addInitScript((value) => localStorage.setItem("szpmath", value), JSON.stringify({ state: { theme, sidebarOpen: true, systemDisplay: display }, version: 1 }));
const page = await context.newPage();
page.on("pageerror", (e) => console.log("pageerror:", e.message.slice(0, 400)));
page.on("console", (m) => m.type() === "error" && console.log("console:", m.text().slice(0, 400)));
for (let i = 0; i < 20; i++) { try { await page.goto("http://localhost:4173/#/m/algebre/pivot-gauss"); break; } catch { await page.waitForTimeout(500); } }
await page.locator('html[data-engine="ready"]').waitFor({ timeout: 60000 });
await page.getByRole("button", { name: "Exemples" }).click();
await page.locator("button", { hasText: /solution|pivot/ }).nth(Number(index)).click();
await page.getByTestId("explanation").waitFor();
await page.waitForTimeout(900);
if (inspect === "value") await page.locator('[data-testid="explanation"] [role="cell"]').nth(5).click();
if (inspect === "concept") await page.locator('[data-testid="explanation"] [data-concept]').first().click();
await page.waitForTimeout(400);
await page.screenshot({ path: path.join(out, `gauss-${index}-${theme}-${display}${inspect ? "-" + inspect : ""}.png`) });
console.log("steps:", await page.locator("[data-step]").count(), "| text:", (await page.getByTestId("explanation").innerText()).replace(/\s+/g, " ").slice(0, 500));
await browser.close();

// Visual review of the Gauss page: solves an example and captures the page.
// Usage: node e2e/tools/gauss-shot.mjs <out-dir> [example index] [theme] [display] [inspect]
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import path from "node:path";
const [out, index = "0", theme = "light", display = "matrix", inspect = ""] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 1440, height: Number(process.env.SHOT_HEIGHT ?? 1500) } });
await context.addInitScript((value) => localStorage.setItem("szpmath", value), JSON.stringify({ state: { welcomeSeen: true, theme, sidebarOpen: true, systemDisplay: display }, version: 1 }));
const page = await context.newPage();
page.on("pageerror", (e) => console.log("pageerror:", e.message.slice(0, 400)));
page.on("console", (m) => m.type() === "error" && console.log("console:", m.text().slice(0, 400)));
for (let i = 0; i < 20; i++) { try { await page.goto((process.env.SZP_ORIGIN ?? "http://localhost:4173") + "/#/m/algebre/pivot-gauss"); break; } catch { await page.waitForTimeout(500); } }
await page.locator('html[data-engine="ready"]').waitFor({ timeout: 60000 });
await page.getByRole("button", { name: "Exemples" }).click();
await page.locator("button", { hasText: /solution|pivot/ }).nth(Number(index)).click();
await page.getByTestId("explanation").waitFor();
await page.waitForTimeout(900);
if (inspect === "value") await page.locator('[data-testid="explanation"] [role="gridcell"]').nth(5).click();
if (inspect === "concept") await page.locator('[data-testid="explanation"] [data-concept]').first().click();
if (inspect === "practice" || inspect === "guide") {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("practice").waitFor();
}
if (inspect === "guide") {
  const first = page.locator('[data-question="echelon"]');
  await first.getByTestId("validate").click();
  await first.getByRole("button", { name: "Reprendre pas à pas" }).click();
  for (const text of ["L1 <-> L2", "L2 <- L2 - 2L1", "L3 <- 2L3 - 8L1"]) {
    await first.getByLabel("Opération sur les lignes").fill(text);
    await first.getByTestId("apply-operation").click();
    await page.waitForTimeout(300);
  }
  await first.getByLabel("Opération sur les lignes").fill("L3 <- L3 - 12/5 L2");
}
await page.waitForTimeout(400);
await page.screenshot({ path: path.join(out, `gauss-${index}-${theme}-${display}${inspect ? "-" + inspect : ""}.png`) });
if (!inspect.startsWith("p") && inspect !== "guide") console.log("steps:", await page.locator("[data-step]").count(), "| text:", (await page.getByTestId("explanation").innerText()).replace(/\s+/g, " ").slice(0, 500));
await browser.close();

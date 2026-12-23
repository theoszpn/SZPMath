// Visual review of a built page: opens it, loads a built-in example by name, captures it.
// Usage: node e2e/tools/page-shot.mjs <out-file> <module/page> "<example name>" [theme] [height] [practice]
import { chromium } from "@playwright/test";
const [out, route, example, theme = "light", height = "1400", practice = ""] = process.argv.slice(2);
const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 1440, height: Number(height) } });
await context.addInitScript((value) => localStorage.setItem("szpmath", value), JSON.stringify({ state: { welcomeSeen: true, theme, sidebarOpen: true }, version: 1 }));
const page = await context.newPage();
page.on("pageerror", (e) => console.log("pageerror:", e.message.slice(0, 400)));
page.on("console", (m) => m.type() === "error" && console.log("console:", m.text().slice(0, 400)));
await page.goto(`${process.env.SZP_ORIGIN ?? "http://localhost:4173"}/#/m/${route}`);
await page.locator('html[data-engine="ready"]').waitFor({ timeout: 60000 });
await page.getByRole("button", { name: "Exemples" }).click();
await page.getByRole("button", { name: example, exact: true }).click();
await page.getByTestId("explanation").waitFor();
if (practice) {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("practice").waitFor();
}
await page.waitForTimeout(900);
await page.screenshot({ path: out });
console.log((await page.locator('[data-zone="output"], [data-output]').first().innerText()).replace(/\s+/g, " ").slice(0, 300));
await browser.close();

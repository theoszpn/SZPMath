// Visual review of the print layout (what a PDF export contains): first A4 page of the Gauss page.
// Usage: node e2e/tools/print-shot.mjs <out-file> [theme]
import { chromium } from "@playwright/test";
const [out, theme = "light"] = process.argv.slice(2);
const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
await context.addInitScript((value) => localStorage.setItem("szpmath", value), JSON.stringify({ state: { welcomeSeen: true, theme }, version: 1 }));
const page = await context.newPage();
await page.goto((process.env.SZP_ORIGIN ?? "http://localhost:4173") + "/#/m/algebre/pivot-gauss");
await page.locator('html[data-engine="ready"]').waitFor({ timeout: 60000 });
await page.getByRole("button", { name: "Exemples" }).click();
await page.getByRole("button", { name: "Une unique solution", exact: true }).click();
await page.getByTestId("explanation").waitFor();
await page.waitForTimeout(800);
await page.pdf({ path: out.replace(/\.png$/, ".pdf"), format: "A4", printBackground: true });
await page.emulateMedia({ media: "print" });
await page.evaluate(() => window.dispatchEvent(new Event("beforeprint")));
await page.setViewportSize({ width: 794, height: 1123 });
await page.screenshot({ path: out });
await browser.close();

// Visual review of the Transformations page.
// Usage: node e2e/tools/visual-shot.mjs <out-file> "<example name>" [dimension 2|3] [theme] [progress 0..1] [combination] [WxH]
import { chromium } from "@playwright/test";
const [out, example, dimension = "2", theme = "light", progress = "1", combination = "", size = "1440x1000"] = process.argv.slice(2);
const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: Number(size.split("x")[0]), height: Number(size.split("x")[1]) } });
await context.addInitScript((value) => localStorage.setItem("szpmath", value), JSON.stringify({ state: { welcomeSeen: true, theme, sidebarOpen: true }, version: 1 }));
const page = await context.newPage();
page.on("pageerror", (e) => console.log("pageerror:", e.message.slice(0, 400)));
page.on("console", (m) => m.type() === "error" && console.log("console:", m.text().slice(0, 400)));
await page.goto((process.env.SZP_ORIGIN ?? "http://localhost:4173") + "/#/m/algebre/transformations");
await page.locator('html[data-engine="ready"]').waitFor({ timeout: 60000 });
if (dimension === "3") await page.getByRole("radiogroup", { name: "Espace" }).getByText("Espace (3D)").click();
await page.getByRole("button", { name: example, exact: true }).click();
await page.getByTestId("scene").waitFor();
await page.waitForTimeout(2600);
if (progress !== "1") await page.getByLabel("Avancement de la transformation").fill(progress);
if (combination) await page.getByRole("switch", { name: "Combinaison linéaire des colonnes" }).click();
await page.waitForTimeout(400);
await page.screenshot({ path: out });
console.log("segments:", await page.locator('[data-testid="scene"] line').count());
await browser.close();

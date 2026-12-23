// Captures the guided tour (SPEC §8.12): every step, in both themes, and a contact sheet. The welcome
// that leads into it has its own tool (welcome-shots.mjs).
// Usage: node e2e/tools/tour-shots.mjs <dir> [WxH]   (needs the preview server; SZP_ORIGIN as for the tests)
import { chromium } from "@playwright/test";
import { mkdirSync, readFileSync } from "node:fs";
import path from "node:path";

const origin = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const dir = path.resolve(process.argv[2] ?? "docs/tour");
const [width, height] = (process.argv[3] ?? "1280x680").split("x").map(Number);
mkdirSync(dir, { recursive: true });
const browser = await chromium.launch();
const shots = [];

for (const theme of ["light", "dark"]) {
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
  // A first launch: nothing says the welcome was seen.
  await context.addInitScript((value) => { if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value); }, JSON.stringify({ state: { theme }, version: 1 }));
  const page = await context.newPage();
  const shoot = async (name) => {
    await page.waitForTimeout(350);
    const file = path.join(dir, `${name}-${theme}.png`);
    await page.screenshot({ path: file });
    shots.push({ name, theme, file });
  };
  await page.goto(origin);
  await page.getByTestId("welcome").waitFor();
  while ((await page.getByTestId("welcome-finish").count()) === 0) await page.getByTestId("welcome-next").click();
  await page.getByTestId("welcome-finish").click();
  const bubble = page.locator("[data-tour-step]");
  await page.locator('[data-tour-step="value"]').waitFor({ timeout: 90_000 });
  for (let i = 1; ; i++) {
    const id = await bubble.getAttribute("data-tour-step");
    await shoot(`${String(i).padStart(2, "0")}-${id}`);
    const next = bubble.getByRole("button", { name: "Suivant" });
    if ((await next.count()) === 0) break;
    await next.click();
    await page.waitForFunction((previous) => document.querySelector("[data-tour-step]")?.getAttribute("data-tour-step") !== previous, id);
  }
  await context.close();
}

// The contact sheet: light on the left, dark on the right, one row per step.
const names = [...new Set(shots.map((shot) => shot.name))];
const cell = (shot) => `<figure><img src="data:image/png;base64,${readFileSync(shot.file).toString("base64")}"><figcaption>${shot.name} · ${shot.theme}</figcaption></figure>`;
const html = `<style>body{margin:16px;font:13px Arial;background:#fff}div{display:grid;grid-template-columns:1fr 1fr;gap:12px}figure{margin:0}img{width:100%;border:1px solid #ccc;display:block}figcaption{padding:4px 0 8px;color:#444}</style><div>${names.map((name) => shots.filter((shot) => shot.name === name).map(cell).join("")).join("")}</div>`;
const sheet = await browser.newPage({ viewport: { width: 1640, height: 900 } });
await sheet.setContent(html);
await sheet.screenshot({ path: path.join(dir, "contact-sheet.png"), fullPage: true });
await browser.close();
console.log(`${shots.length} captures and contact-sheet.png in ${dir}`);

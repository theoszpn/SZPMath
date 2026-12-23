// Captures every section of the component gallery in both themes, plus the shell,
// into docs/gallery. Needs the web build served on :4173 (npm run preview -w app).
// Usage: node e2e/tools/gallery.mjs [module]
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const out = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../docs/gallery");
const module = process.argv[2] ?? "algebre";
const slug = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const browser = await chromium.launch();

for (const theme of ["light", "dark"]) {
  const dir = path.join(out, theme);
  mkdirSync(dir, { recursive: true });
  // A tall viewport so every section fits without scrolling inside the page.
  const context = await browser.newContext({ viewport: { width: 1920, height: 4000 } });
  await context.addInitScript((value) => localStorage.setItem("szpmath", value), JSON.stringify({ state: { welcomeSeen: true, theme, sidebarOpen: true }, version: 1 }));
  const page = await context.newPage();
  page.on("pageerror", (error) => console.log(`[${theme}] page error: ${error.message.slice(0, 200)}`));

  await page.goto((process.env.SZP_ORIGIN ?? "http://localhost:4173") + "/#/galerie");
  await page.locator('select[aria-label="Module"]').selectOption(module);
  await page.waitForFunction(() => document.fonts.status === "loaded");
  await page.waitForTimeout(2500);
  const sections = page.locator("[data-gallery-section]");
  for (let i = 0; i < (await sections.count()); i++) {
    const section = sections.nth(i);
    const name = await section.getAttribute("data-gallery-section");
    await section.scrollIntoViewIfNeeded();
    await page.waitForTimeout(250);
    await section.screenshot({ path: path.join(dir, `${String(i + 1).padStart(2, "0")}-${slug(name)}.png`) });
  }

  const shell = [["home", "/"], ["page", "/m/algebre/pivot-gauss"], ["settings", "/reglages"]];
  for (const [name, route] of shell) {
    for (const [w, h] of [[1920, 1080], [1280, 680]]) {
      await page.setViewportSize({ width: w, height: h });
      await page.goto(`${process.env.SZP_ORIGIN ?? "http://localhost:4173"}/#${route}`);
      await page.waitForTimeout(1600);
      await page.screenshot({ path: path.join(dir, `shell-${name}-${w}x${h}.png`) });
    }
  }
  await context.close();
}
await browser.close();
console.log("gallery written to", out);

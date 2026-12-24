// WCAG 2.2 AA scan with axe-core (bundled npm package, injected offline) of every route given, in both themes:
// the empty page, the first example solved, the inspector open, and practice mode.
// Usage: node docs/audit/2026-12-23/tools/axe.mjs <out.json> <route> ...
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";

const require = createRequire(new URL("../../../../e2e/package.json", import.meta.url));
const axeSource = readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");
const origin = process.env.SZP_ORIGIN ?? "http://localhost:4501";
const [out, ...routes] = process.argv.slice(2);
const results = [];

const browser = await chromium.launch();
for (const route of routes) {
  for (const theme of ["light", "dark"]) {
    const context = await browser.newContext({ viewport: { width: 1280, height: 680 }, reducedMotion: "reduce" });
    await context.addInitScript((value) => { if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value); }, JSON.stringify({ state: { theme, sidebarOpen: true, welcomeSeen: true }, version: 1 }));
    const page = await context.newPage();
    const scan = async (state) => {
      await page.waitForTimeout(400);
      await page.evaluate(axeSource);
      const found = await page.evaluate(() => window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] } }));
      for (const v of found.violations) {
        results.push({ route, theme, state, id: v.id, impact: v.impact, tags: v.tags.filter((t) => t.startsWith("wcag") || t === "best-practice"), help: v.help, count: v.nodes.length, nodes: v.nodes.slice(0, 4).map((n) => ({ target: n.target.join(" "), html: n.html.slice(0, 160), summary: (n.failureSummary ?? "").split("\n").slice(1, 3).join(" ").slice(0, 200) })) });
      }
    };
    try {
      await page.goto(`${origin}/#/${route === "accueil" ? "" : route}`);
      await page.waitForSelector('html[data-engine="ready"]', { timeout: 90_000 });
      await scan("empty");
      if (await page.getByTestId("solve").count()) {
        const examples = page.getByRole("button", { name: "Exemples", exact: true });
        if (await examples.count()) {
          await examples.click();
          await scan("examples-menu");
          await page.getByRole("dialog", { name: "Exemples" }).getByRole("button").first().click();
          await page.getByTestId("explanation").waitFor({ timeout: 30_000 });
          await scan("example");
          const word = page.getByTestId("explanation").locator("[data-concept]:visible").first();
          if (await word.count()) { await word.click(); await scan("inspector"); await page.keyboard.press("Escape"); }
        }
        const mode = page.getByRole("radiogroup", { name: "Mode" });
        if (await mode.count()) {
          await mode.getByText("Entraînement").click();
          await page.waitForTimeout(800);
          const validate = page.getByTestId("validate").first();
          if (await validate.count()) await validate.click();
          await scan("practice");
        }
      }
    } catch (error) {
      results.push({ route, theme, state: "audit", id: "AUDIT-STOPPED", impact: "n/a", help: String(error.message).split("\n")[0], count: 1, nodes: [], tags: [] });
    }
    await context.close();
    writeFileSync(out, JSON.stringify(results, null, 1));
  }
}
await browser.close();
const byRule = new Map();
for (const r of results) byRule.set(r.id, (byRule.get(r.id) ?? 0) + r.count);
console.log([...byRule].map(([id, n]) => `${id}: ${n}`).join("\n") || "no violation");

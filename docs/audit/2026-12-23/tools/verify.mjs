// Measurements behind the smaller findings: wrapped segmented labels, wrapped action rows, pill labels that differ
// from the page title, glossary titles used twice, "Bonus" pages announced as "Hors programme", truncated recents.
import { open, go, example } from "./lib.mjs";
import { readFileSync, readdirSync } from "node:fs";
const routes = readFileSync("e2e/measurements/routes.txt", "utf8").trim().split("\n");
const { browser, page } = await open();
const wrappedSegments = [], wrappedActions = [], pillVsTitle = [], labelClash = [];
for (const route of routes) {
  await go(page, route);
  const m = await page.evaluate(() => {
    const seg = [...document.querySelectorAll("main [role=radio]")].filter((el) => { const lh = parseFloat(getComputedStyle(el).lineHeight) || 18; const r = document.createRange(); r.selectNodeContents(el); return r.getClientRects().length > 1 && r.getBoundingClientRect().height > lh * 1.5; }).map((el) => el.innerText.replace(/\n/g, " "));
    const solve = document.querySelector("[data-testid=solve]");
    const row = solve?.parentElement;
    const tops = row ? [...row.children].map((c) => Math.round(c.getBoundingClientRect().top)) : [];
    const pill = document.querySelector("header [aria-current=page], [aria-current=page]")?.innerText?.trim();
    const h1 = document.querySelector("main h1")?.childNodes[0]?.textContent?.trim() ?? document.querySelector("h1")?.innerText.split("\n")[0];
    const badge = [...document.querySelectorAll("main h1 ~ *, main h1 *")].map((e) => e.innerText).find((t) => /^(Bonus|Hors programme)$/.test(t ?? ""));
    return { seg, wraps: new Set(tops).size > 1, pill, h1, badge };
  });
  const name = route.replace("m/", "");
  if (m.seg.length) wrappedSegments.push(`${name}: ${m.seg.join(" / ")}`);
  if (m.wraps) wrappedActions.push(name);
  if (m.pill && m.h1 && m.pill !== m.h1) pillVsTitle.push(`${m.pill} → ${m.h1}`);
  if (m.badge === "Bonus") {
    await example(page, 0).catch(() => {});
    const inside = await page.getByTestId("explanation").innerText().catch(() => "");
    if (/Hors programme/.test(inside)) labelClash.push(name);
  }
}
console.log("SEGMENTED LABELS ON TWO LINES AT 1280:", wrappedSegments.length, "\n " + wrappedSegments.join("\n "));
console.log("ACTION ROW WRAPS:", wrappedActions.length, wrappedActions.join(", "));
console.log("PILL ≠ TITLE:", pillVsTitle.length, "\n " + pillVsTitle.join("\n "));
console.log("BONUS PAGES WHOSE EXPLANATION SAYS « Hors programme »:", labelClash.join(", "));
const titles = new Map();
for (const f of readdirSync("app/content/fr/glossary")) { const data = JSON.parse(readFileSync(`app/content/fr/glossary/${f}`, "utf8")); for (const e of Array.isArray(data) ? data : Object.values(data).flat()) if (e?.title) titles.set(e.title, (titles.get(e.title) ?? 0) + 1); }
console.log("GLOSSARY TITLES USED MORE THAN ONCE:", [...titles].filter(([, n]) => n > 1).map(([t, n]) => `${t} ×${n}`).join(", ") || "(could not read the files this way)");
await browser.close();

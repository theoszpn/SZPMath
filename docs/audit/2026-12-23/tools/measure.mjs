// Measures, on every page at 1280×680: whether the main button is visible without scrolling,
// the tooltip of the icon buttons, and the target size of every control (WCAG 2.5.8: 24×24).
import { open, go } from "./lib.mjs";
import { readFileSync } from "node:fs";
const routes = readFileSync("e2e/measurements/routes.txt", "utf8").trim().split("\n");
const { browser, page } = await open();
for (const route of routes) {
  await go(page, route);
  const m = await page.evaluate(() => {
    const solve = document.querySelector("[data-testid=solve]");
    const r = solve?.getBoundingClientRect();
    const small = [...document.querySelectorAll("main button, main a, main input, main select, main [role=radio], main [role=button]")].filter((el) => { const b = el.getBoundingClientRect(); return b.width > 0 && (b.width < 24 || b.height < 24); }).map((el) => `${el.tagName.toLowerCase()}«${(el.getAttribute("aria-label") ?? el.innerText ?? "").slice(0, 18)}» ${Math.round(el.getBoundingClientRect().width)}×${Math.round(el.getBoundingClientRect().height)}`);
    const untitled = [...document.querySelectorAll("main button")].filter((b) => !b.innerText.trim() && !b.title).length;
    return { solveBottom: r ? Math.round(r.bottom) : null, below: r ? r.bottom > innerHeight : null, title: solve?.title ?? "", small: [...new Set(small)].slice(0, 6), smallCount: small.length, iconButtonsWithoutTitle: untitled };
  });
  console.log(route.replace("m/", ""), JSON.stringify(m));
}
await browser.close();

// Keyboard audit: tabs through a page and prints each stop with its focus indicator.
// Usage: node e2e/tools/keys.mjs <route> [count]
import { chromium } from "@playwright/test";
const [route, count = "40"] = process.argv.slice(2);
const origin = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 680 } });
await page.goto(`${origin}/#/${route}`);
await page.waitForSelector('html[data-engine="ready"]', { timeout: 90_000 });
await page.waitForTimeout(500);
await page.locator("main input, main button").first().focus();
for (let i = 0; i < Number(count); i++) {
  await page.keyboard.press("Tab");
  const stop = await page.evaluate(() => {
    const el = document.activeElement;
    if (!el || el === document.body) return "body";
    const style = getComputedStyle(el);
    const ring = style.outlineStyle !== "none" && parseFloat(style.outlineWidth) > 0 ? `outline ${style.outlineWidth}` : style.boxShadow !== "none" ? "shadow" : "NO FOCUS INDICATOR";
    const rect = el.getBoundingClientRect();
    const seen = rect.bottom > 0 && rect.top < innerHeight && rect.right > 0 && rect.left < innerWidth ? "" : " OFFSCREEN";
    const name = el.getAttribute("aria-label") ?? el.innerText?.replace(/\s+/g, " ").slice(0, 40) ?? "";
    return `${el.tagName.toLowerCase()}[${el.getAttribute("role") ?? ""}] «${name}» ${ring}${seen}`;
  });
  console.log(`${i + 1}. ${stop}`);
}
await browser.close();

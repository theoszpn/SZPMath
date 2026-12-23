// Contrast audit of the rendered pages: every piece of text against the background actually painted
// behind it, in both themes. Prints what falls under WCAG AA (4.5, or 3 for large or bold-large text).
// Usage: node e2e/tools/contrast.mjs <route> ...   (a route may end with "!example" to solve the first example,
//        "!practice" to also switch to practice mode)
import { chromium } from "@playwright/test";

const origin = process.env.SZP_ORIGIN ?? "http://localhost:4173";

function scan() {
  const parse = (value) => {
    const n = value.match(/[\d.]+/g)?.map(Number) ?? [0, 0, 0, 0];
    const k = value.startsWith("color(srgb") ? 255 : 1;
    return [n[0] * k, n[1] * k, n[2] * k, n[3] ?? 1];
  };
  const over = (top, bottom) => [0, 1, 2].map((i) => top[i] * top[3] + bottom[i] * (1 - top[3])).concat(1);
  const lum = (c) => {
    const [r, g, b] = c.slice(0, 3).map((v) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const background = (element) => {
    const layers = [];
    for (let node = element; node; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.backgroundImage !== "none") return null; // gradients and images are judged by eye
      const colour = parse(style.backgroundColor);
      if (colour[3] > 0) layers.push(colour);
      if (colour[3] >= 1) break;
    }
    let result = [255, 255, 255, 1];
    for (const layer of layers.reverse()) result = over(layer, result);
    return result;
  };
  const found = new Map();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent.trim();
    const element = node.parentElement;
    if (!text || !element || element.closest("svg, [aria-hidden='true'], .katex-mathml")) continue;
    const rect = element.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) continue;
    const style = getComputedStyle(element);
    if (style.visibility === "hidden" || Number(style.opacity) === 0) continue;
    if (element.closest("button:disabled, [aria-disabled='true']")) continue;
    const bg = background(element);
    if (!bg) continue;
    let opacity = 1;
    for (let up = element; up; up = up.parentElement) opacity *= Number(getComputedStyle(up).opacity);
    const colour = parse(style.color);
    const fg = over([colour[0], colour[1], colour[2], colour[3] * opacity], bg);
    const [hi, lo] = [lum(fg), lum(bg)].sort((a, b) => b - a);
    const ratio = (hi + 0.05) / (lo + 0.05);
    const size = parseFloat(style.fontSize);
    const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700);
    if (ratio < (large ? 3 : 4.5)) {
      const cls = typeof element.className === "string" ? element.className.split(" ")[0].replace(/^_/, "").replace(/_[a-z0-9]+_\d+$/i, "") : "";
      const key = `${ratio.toFixed(2)} ${element.tagName.toLowerCase()}.${cls} ${Math.round(size)}px`;
      if (!found.has(key)) found.set(key, text.slice(0, 40));
    }
  }
  return [...found].map(([key, text]) => `${key} «${text}»`);
}

const browser = await chromium.launch();
for (const spec of process.argv.slice(2)) {
  const [route, ...flags] = spec.split("!");
  for (const theme of ["light", "dark"]) {
    const context = await browser.newContext({ viewport: { width: 1280, height: 680 } });
    await context.addInitScript((value) => { if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value); }, JSON.stringify({ state: { welcomeSeen: true, theme, sidebarOpen: true }, version: 1 }));
    const page = await context.newPage();
    await page.goto(`${origin}/#/${route === "accueil" ? "" : route}`);
    await page.waitForSelector('html[data-engine="ready"]', { timeout: 90_000 });
    if (flags.includes("example") || flags.includes("practice")) {
      await page.getByRole("button", { name: "Exemples", exact: true }).click();
      await page.getByRole("dialog", { name: "Exemples" }).getByRole("button").first().click();
      await page.getByTestId("explanation").waitFor();
      const word = page.getByTestId("explanation").locator("[data-concept]").first();
      if (await word.count()) await word.click();
    }
    if (flags.includes("practice")) {
      await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
      await page.getByTestId("validate").first().click();
    }
    await page.waitForTimeout(1200);
    for (const line of await page.evaluate(scan)) console.log(`${spec} ${theme}: ${line}`);
    await context.close();
  }
}
await browser.close();

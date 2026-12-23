// UI/UX audit of the running web build: walks pages in both themes at a small and a large window,
// reports what overflows, is clipped or leaves the window, and saves captures for visual review.
// Usage: node e2e/tools/audit.mjs <out-dir> [--themes=light,dark] [--sizes=1280x680,1920x1080] [--shots] [--steps=examples,inspector,formulas,practice] <route> ...
//   a route is written without its leading slash (m/algebre/determinant, galerie, accueil)
import { chromium } from "@playwright/test";
import { appendFileSync, mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";

const args = process.argv.slice(2);
const option = (name, fallback) => (args.find((a) => a.startsWith(`--${name}=`)) ?? `--${name}=${fallback}`).split("=")[1];
const [outDir, ...routes] = args.filter((a) => !a.startsWith("--"));
const themes = option("themes", "light,dark").split(",");
const sizes = option("sizes", "1280x680,1920x1080").split(",");
const steps = option("steps", "examples,inspector,formulas,practice").split(",");
const shots = args.includes("--shots");
const origin = process.env.SZP_ORIGIN ?? "http://localhost:4173";
mkdirSync(outDir, { recursive: true });

/** Runs in the page: everything that overflows its box, is cut, or leaves the window. */
function detect() {
  const issues = [];
  const describe = (el) => {
    const parts = [];
    for (let node = el; node && node !== document.body && parts.length < 4; node = node.parentElement) {
      const cls = typeof node.className === "string" ? node.className.split(" ")[0].replace(/^_/, "").replace(/_[a-z0-9]+_\d+$/i, "") : "";
      parts.unshift(`${node.tagName.toLowerCase()}${cls ? "." + cls : ""}${node.dataset?.testid ? `[${node.dataset.testid}]` : ""}`);
    }
    return `${parts.join(">")} «${(el.innerText ?? el.textContent ?? "").replace(/\s+/g, " ").slice(0, 50)}»`;
  };
  const doc = document.documentElement;
  if (doc.scrollWidth > doc.clientWidth + 1) issues.push(`document scrolls sideways by ${doc.scrollWidth - doc.clientWidth}px`);
  const scrollsX = (el) => ["auto", "scroll"].includes(getComputedStyle(el).overflowX);
  const clips = (el) => ["hidden", "clip"].includes(getComputedStyle(el).overflowX);
  for (const el of document.querySelectorAll("body *")) {
    if (el.closest(".katex") && !el.classList.contains("katex-display")) continue;
    if (el.closest("svg") && el.tagName !== "svg") continue;
    const rect = el.getBoundingClientRect();
    if (rect.width <= 2 || rect.height <= 2) continue;
    const style = getComputedStyle(el);
    if (style.visibility === "hidden" || style.position === "fixed") continue;
    const over = el.scrollWidth - el.clientWidth;
    if (over > 1 && el.clientWidth > 0 && style.display !== "inline") {
      if (scrollsX(el)) issues.push(`scrolls sideways (${over}px): ${describe(el)}`);
      else if (clips(el)) {
        if (style.textOverflow === "ellipsis") issues.push(`truncated (${over}px): ${describe(el)}`);
        else if (!el.matches("input, textarea")) issues.push(`CLIPPED (${over}px): ${describe(el)}`);
      } else {
        // Visible overflow: a defect when no ancestor scrolls it and it paints over a neighbour.
        let host = el.parentElement;
        while (host && !scrollsX(host) && !clips(host)) host = host.parentElement;
        const hostRect = (host ?? doc).getBoundingClientRect();
        if (rect.left + el.scrollWidth > hostRect.right + 1) issues.push(`OVERFLOWS its container (${over}px): ${describe(el)}`);
        else issues.push(`spills (${over}px): ${describe(el)}`);
      }
    }
    if (rect.right > innerWidth + 1 && rect.left < innerWidth) {
      let host = el.parentElement;
      while (host && !scrollsX(host) && !clips(host)) host = host.parentElement;
      if (!host) issues.push(`LEAVES the window (${Math.round(rect.right - innerWidth)}px): ${describe(el)}`);
    }
  }
  // The same message once, with its count.
  const counts = new Map();
  for (const issue of issues) counts.set(issue, (counts.get(issue) ?? 0) + 1);
  return [...counts].map(([issue, n]) => (n > 1 ? `${issue} ×${n}` : issue));
}

const report = [];
// The report is written as it grows: a run that stops halfway keeps what it found.
const reportFile = path.join(outDir, "report.txt");
writeFileSync(reportFile, "");
const browser = await chromium.launch();
for (const route of routes) {
  for (const theme of themes) {
    for (const size of sizes) {
      const [width, height] = size.split("x").map(Number);
      const context = await browser.newContext({ viewport: { width, height } });
      await context.addInitScript((value) => {
        if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value);
      }, JSON.stringify({ state: { welcomeSeen: true, theme, sidebarOpen: true }, version: 1 }));
      const page = await context.newPage();
      const tag = `${route.replace(/\//g, "_")}.${theme}.${width}`;
      const log = (state, lines) => {
        for (const line of lines) {
          report.push(`${tag} [${state}] ${line}`);
          appendFileSync(reportFile, `${tag} [${state}] ${line}\n`);
        }
      };
      page.on("pageerror", (error) => log("error", [`page error: ${error.message}`]));
      page.on("console", (message) => message.type() === "error" && log("error", [`console: ${message.text()}`]));
      const check = async (state, { tall = false } = {}) => {
        await page.waitForTimeout(350);
        log(state, await page.evaluate(detect));
        if (!shots) return;
        if (tall) {
          // The output zone scrolls inside the window: grow the window to show all of it.
          const extra = await page.evaluate(() => Math.max(0, ...[...document.querySelectorAll("*")].map((el) => (getComputedStyle(el).overflowY === "auto" ? el.scrollHeight - el.clientHeight : 0))));
          await page.setViewportSize({ width, height: Math.min(height + extra, 9000) });
          await page.waitForTimeout(250);
        }
        await page.screenshot({ path: path.join(outDir, `${tag}.${state}.png`) });
        if (tall) await page.setViewportSize({ width, height });
      };
      try {
      await page.goto(`${origin}/#/${route === "accueil" ? "" : route}`);
      await page.waitForSelector('html[data-engine="ready"]', { timeout: 90_000 });
      await page.waitForTimeout(600);
      await check("empty");
      const solver = await page.getByTestId("solve").count();
      if (solver && steps.includes("examples")) {
        const examples = page.getByRole("button", { name: "Exemples", exact: true });
        let names = [];
        if (await examples.count()) {
          await examples.click();
          const menu = page.getByRole("dialog", { name: "Exemples" });
          names = await menu.getByRole("button").allInnerTexts();
          await check("examples-menu");
          await page.keyboard.press("Escape");
        }
        for (const [i, name] of names.entries()) {
          await examples.click();
          await page.getByRole("dialog", { name: "Exemples" }).getByRole("button", { name, exact: true }).click();
          try {
            await page.getByTestId("explanation").waitFor({ timeout: 30_000 });
          } catch {
            log(`example-${i + 1}`, [`NO EXPLANATION for « ${name} »`]);
            continue;
          }
          await page.waitForTimeout(500);
          await check(`example-${i + 1}`, { tall: true });
        }
        if (names.length && steps.includes("inspector")) {
          const anyButton = page.getByTestId("explanation").locator("[data-v]:visible").first();
          if (await anyButton.count()) {
            await anyButton.click();
            await check("inspector-value");
            await page.keyboard.press("Escape");
            if (await page.getByRole("complementary", { name: "Inspecteur" }).count()) log("inspector-value", ["Escape does not close the inspector"]);
          }
          const concept = page.getByTestId("explanation").locator("[data-concept]:visible").first();
          if (await concept.count()) {
            await concept.click();
            await check("inspector-concept");
            await page.keyboard.press("Escape");
          } else log("inspector-concept", ["no [data-concept] in the explanation"]);
        }
        if (steps.includes("formulas")) {
          const formulas = page.getByRole("button", { name: "Formulaire" });
          if ((await formulas.count()) && (await formulas.isEnabled())) {
            await formulas.click();
            await check("formulas");
            await page.keyboard.press("Escape");
            if (await page.getByTestId("formula-sheet").count()) log("formulas", ["Escape does not close the formula sheet"]);
          }
        }
        if (steps.includes("practice")) {
          const mode = page.getByRole("radiogroup", { name: "Mode" });
          if (await mode.count()) {
            await mode.getByText("Entraînement").click();
            await page.waitForTimeout(800);
            await check("practice", { tall: true });
            const validate = page.getByTestId("validate").first();
            if (await validate.count()) {
              await validate.click();
              await page.waitForTimeout(600);
              await check("practice-wrong", { tall: true });
            }
          }
        }
      } else if (!solver) {
        await check("page", { tall: true });
      }
      } catch (error) {
        // One page that cannot be walked must not lose the others.
        log("audit", [`AUDIT STOPPED: ${String(error.message).split("\n")[0]}`]);
      }
      await context.close();
    }
  }
}
await browser.close();
console.log(report.join("\n") || "nothing found");

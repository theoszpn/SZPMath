// Shared helpers of the 2026-12-23 audit scripts (run from the repository root, against a served build).
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import path from "node:path";

export const origin = process.env.SZP_ORIGIN ?? "http://localhost:4501";
export const outDir = process.env.AUDIT_OUT ?? "e2e/measurements/audit/walk";
mkdirSync(outDir, { recursive: true });

export async function open({ theme = "light", width = 1280, height = 680, route = "", storage } = {}) {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width, height }, acceptDownloads: true });
  await context.addInitScript(
    ([value, extra]) => {
      if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value);
      if (extra) for (const [k, v] of Object.entries(extra)) if (!localStorage.getItem(k)) localStorage.setItem(k, v);
    },
    [JSON.stringify({ state: { theme, sidebarOpen: true, welcomeSeen: true }, version: 1 }), storage ?? null],
  );
  const page = await context.newPage();
  page.on("pageerror", (error) => console.log(`PAGE ERROR: ${error.message}`));
  page.on("console", (m) => m.type() === "error" && console.log(`CONSOLE: ${m.text()}`));
  await page.goto(`${origin}/#/${route}`);
  await page.waitForSelector('html[data-engine="ready"]', { timeout: 90_000 });
  await page.waitForTimeout(500);
  return { browser, context, page };
}

export const go = async (page, route) => {
  await page.goto(`${origin}/#/${route}`);
  await page.waitForTimeout(700);
};

export const shot = (page, name, options = {}) => page.screenshot({ path: path.join(outDir, `${name}.png`), ...options });

/** A screenshot of the whole explanation: the window grows to show what scrolls inside it. */
export async function tallShot(page, name) {
  const size = page.viewportSize();
  const extra = await page.evaluate(() => Math.max(0, ...[...document.querySelectorAll("*")].map((el) => (getComputedStyle(el).overflowY === "auto" ? el.scrollHeight - el.clientHeight : 0))));
  await page.setViewportSize({ width: size.width, height: Math.min(size.height + extra, 9000) });
  await page.waitForTimeout(250);
  await shot(page, name);
  await page.setViewportSize(size);
}

export const aria = async (page, selector = "body") => console.log(await page.locator(selector).first().ariaSnapshot());

export async function example(page, index = 0) {
  await page.getByRole("button", { name: "Exemples", exact: true }).click();
  await page.getByRole("dialog", { name: "Exemples" }).getByRole("button").nth(index).click();
  await page.getByTestId("explanation").waitFor({ timeout: 30_000 });
  await page.waitForTimeout(400);
}

// Captures the screenshots of the READMEs into docs/screenshots, in both themes, from the running
// web build: the home page, the Statistiques and Glossaire pages with sample practice results,
// and a few solved pages. Usage: node e2e/tools/readme-shots.mjs  (SZP_ORIGIN as for the tests)
// For a visual review at another size: SHOT_SIZE=1280x680 SHOT_OUT=<dir> captures the same
// screens as the window shows them, without the solved pages.
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const origin = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const review = process.env.SHOT_SIZE;
const [WIDTH, HEIGHT] = (review ?? "1440x900").split("x").map(Number);
const out = process.env.SHOT_OUT ?? path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../docs/screenshots");
mkdirSync(out, { recursive: true });

// Sample results, made up for the pictures: [page, right answers, wrong answers, concept, days ago].
const SAMPLE = [
  ["algebre/pivot-gauss", 14, 3, "systeme-echelonne", 40],
  ["algebre/determinant", 9, 1, "determinant", 33],
  ["algebre/inverse", 4, 6, "pivot", 26],
  ["analyse/derivation", 11, 2, "derivee", 19],
  ["analyse/etude-fonction", 6, 5, "tableau-de-variations", 12],
  ["probabilites/lois-continues", 8, 2, "loi-normale", 6],
  ["stat-inferentielle/tests-conformite", 5, 4, "p-valeur", 2],
  ["optimisation/lagrange", 7, 1, "lagrangien", 0],
];
const STATE = {
  recents: ["/m/analyse/etude-fonction", "/m/algebre/inverse", "/m/probabilites/lois-continues", "/m/optimisation/lagrange"],
  favourites: ["/m/algebre/pivot-gauss", "/m/stat-inferentielle/tests-conformite", "/m/modeles-apprentissage/regression-simple"],
  lastPage: { analyse: "etude-fonction", algebre: "inverse" },
};
/** Solved pages: [file name, route, theme]. The first built-in example is loaded. */
const PAGES = [
  ["pivot-gauss", "algebre/pivot-gauss", "light"],
  ["etude-fonction", "analyse/etude-fonction", "dark"],
  ["programmation-lineaire", "optimisation/programmation-lineaire", "light"],
  ["lois-continues", "probabilites/lois-continues", "dark"],
];

const browser = await chromium.launch();

async function open(theme) {
  const context = await browser.newContext({ viewport: { width: WIDTH, height: HEIGHT }, deviceScaleFactor: 1 });
  await context.addInitScript((value) => {
    if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value);
  }, JSON.stringify({ state: { welcomeSeen: true, ...STATE, theme, sidebarOpen: true }, version: 1 }));
  const page = await context.newPage();
  page.on("pageerror", (error) => console.log(`page error: ${error.message}`));
  await page.goto(origin);
  await page.getByRole("heading", { level: 1 }).waitFor();
  return { context, page };
}

for (const theme of ["light", "dark"]) {
  const { context, page } = await open(theme);
  await page.evaluate(
    (sample) =>
      new Promise((resolve, reject) => {
        const request = indexedDB.open("szpmath", 1);
        request.onerror = () => reject(request.error);
        request.onsuccess = () => {
          const transaction = request.result.transaction("attempts", "readwrite");
          const day = 24 * 60 * 60 * 1000;
          for (const [name, right, wrong, concept, ago] of sample) {
            for (let i = 0; i < right + wrong; i++) {
              // Wrong answers first, so that the recent trend goes up.
              const ok = i >= wrong;
              transaction.objectStore("attempts").add({ page: name, kind: "q", concepts: [concept], verdict: ok ? "correct" : "incorrect", helped: false, first: true, at: Date.now() - ago * day - (right + wrong - i) * 90_000 });
            }
          }
          transaction.oncomplete = () => resolve();
          transaction.onerror = () => reject(transaction.error);
        };
      }),
    SAMPLE,
  );
  for (const [name, route, full] of [["home", "", true], ["statistiques", "statistiques", true], ["glossaire", "glossaire/pivot", false], ...(review ? [["reglages", "reglages", false]] : [])]) {
    await page.goto(`${origin}/#/${route}`);
    await page.reload();
    await page.getByRole("heading", { level: 1 }).waitFor();
    await page.waitForTimeout(1600);
    if (full && !review) {
      // The whole column, not only what fits the window.
      const height = await page.getByRole("main").evaluate((main) => main.firstElementChild.scrollHeight);
      await page.setViewportSize({ width: WIDTH, height: Math.max(HEIGHT, height) });
      await page.waitForTimeout(1200);
    }
    await page.screenshot({ path: path.join(out, `${name}-${theme}.png`) });
    await page.setViewportSize({ width: WIDTH, height: HEIGHT });
  }
  await context.close();
}

for (const [name, route, theme] of review ? [] : PAGES) {
  const { context, page } = await open(theme);
  await page.goto(`${origin}/#/m/${route}`);
  await page.locator('html[data-engine="ready"]').waitFor({ timeout: 60_000 });
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("dialog").getByRole("button").first().click();
  await page.getByTestId("explanation").waitFor();
  await page.waitForTimeout(1200);
  await page.screenshot({ path: path.join(out, `${name}-${theme}.png`) });
  await context.close();
}
await browser.close();
console.log(`screenshots written to ${out}`);

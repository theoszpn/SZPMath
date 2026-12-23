// Milestone 11: the home page with live data, the complete Glossaire and Statistiques pages,
// the search over pages, glossary and formula sheets, and the update notice.
import { expect, test, type Page } from "@playwright/test";
import { WELCOME_SEEN } from "./storage";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const MINUTE = 60_000;

interface Seed {
  page: string;
  ok: boolean;
  concepts?: string[];
  /** Minutes before now. */
  ago: number;
}

/** Local state as the app stores it: settings in localStorage, practice answers in IndexedDB. */
async function seed(page: Page, state: Record<string, unknown>, attempts: Seed[] = []) {
  // Written once: over nothing, or over what every test starts from; never over what the app stored since.
  await page.addInitScript(
    ({ value, start }) => {
      const stored = localStorage.getItem("szpmath");
      if (!stored || stored === start) localStorage.setItem("szpmath", value);
    },
    { value: JSON.stringify({ state: { welcomeSeen: true, ...state }, version: 1 }), start: WELCOME_SEEN },
  );
  await page.goto(ORIGIN);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  if (attempts.length === 0) return;
  await page.evaluate(
    ({ list, minute }) =>
      new Promise<void>((resolve, reject) => {
        const request = indexedDB.open("szpmath", 1);
        request.onupgradeneeded = () => {
          for (const name of ["history", "attempts"]) if (!request.result.objectStoreNames.contains(name)) request.result.createObjectStore(name, { keyPath: "id", autoIncrement: true });
        };
        request.onerror = () => reject(request.error);
        request.onsuccess = () => {
          const transaction = request.result.transaction("attempts", "readwrite");
          const now = Date.now();
          for (const item of list) {
            transaction.objectStore("attempts").add({ page: item.page, kind: "q", concepts: item.concepts ?? [], verdict: item.ok ? "correct" : "incorrect", helped: false, first: true, at: now - item.ago * minute });
          }
          transaction.oncomplete = () => resolve();
          transaction.onerror = () => reject(transaction.error);
        };
      }),
    { list: attempts, minute: MINUTE },
  );
  await page.reload();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
}

/** Five answers on the Gauss page (four right), four on the inverse (one right, about the pivot). */
const ATTEMPTS: Seed[] = [
  ...[true, true, false, true, true].map((ok, i) => ({ page: "algebre/pivot-gauss", ok, concepts: ["systeme-echelonne"], ago: 200 - i })),
  ...[false, false, true, false].map((ok, i) => ({ page: "algebre/inverse", ok, concepts: ["pivot"], ago: 100 - i })),
];
const VISITED = { recents: ["/m/algebre/determinant", "/m/algebre/inverse"], favourites: ["/m/probabilites/lois-continues"], lastPage: { algebre: "determinant" } };

test("first run: the home page welcomes and leads to a first page", async ({ page }) => {
  await seed(page, {});
  await expect(page.getByTestId("home-welcome")).toContainText("Bienvenue dans SZPMath");
  await expect(page.getByTestId("home-suggestion")).toHaveCount(0);
  await expect(page.getByTestId("module-progress")).toHaveCount(0);
  await expect(page.getByTestId("home-practice")).toContainText("Vos résultats d'entraînement apparaîtront ici.");
  await page.getByRole("button", { name: "Ouvrir une première page" }).click();
  await expect(page).toHaveURL(/#\/m\/algebre\/pivot-gauss$/);
});

test("home shows where to resume, what to practise next, favourites and progress", async ({ page }) => {
  await seed(page, VISITED, ATTEMPTS);
  await expect(page.getByTestId("home-welcome")).toHaveCount(0);
  await expect(page.getByTestId("home-resume")).toContainText("Déterminant");
  // The weakest page comes first: one right answer out of four on the inverse.
  const next = page.getByTestId("home-suggestion");
  await expect(next).toContainText("Inverse");
  await expect(next).toContainText("25 % de réussite");
  const algebre = page.getByTestId("module-card").filter({ hasText: "Algèbre linéaire" });
  await expect(algebre.getByTestId("module-progress")).toHaveText("2 pages travaillées · 56 % de réussite");
  await expect(page.getByTestId("module-progress")).toHaveCount(1);
  const practice = page.getByTestId("home-practice");
  await practice.scrollIntoViewIfNeeded();
  await expect(practice).toContainText("Réponses données");
  await expect(practice).toContainText("56 %");
  await expect(page.getByRole("main").getByRole("link", { name: /Lois continues/ })).toBeVisible();
  await next.getByRole("button", { name: "Ouvrir la page" }).click();
  await expect(page).toHaveURL(/#\/m\/algebre\/inverse$/);
});

test("statistics: totals, modules, pages, weakest concepts, sessions and reset", async ({ page }) => {
  await seed(page, VISITED, ATTEMPTS);
  await page.goto(`${ORIGIN}/#/statistiques`);
  const main = page.getByRole("main");
  await expect(main).toContainText("Du premier coup");
  await expect(page.getByTestId("statistics-activity").getByRole("listitem")).toHaveCount(8);
  await expect(page.getByTestId("statistics-activity").getByRole("listitem").last()).toHaveAccessibleName(/: \d+ réponses?$/);

  const module = page.getByTestId("statistics-modules").getByRole("row", { name: /Algèbre linéaire/ });
  await expect(module).toContainText("56 %");
  const gauss = page.getByTestId("statistics-table").getByRole("row", { name: /Pivot de Gauss/ });
  await expect(gauss).toContainText("80 %");
  await expect(gauss).toContainText("Trop peu de réponses");
  await expect(page.getByTestId("statistics-sessions").getByRole("row")).toHaveCount(3);

  // Filtering the pages by module.
  await main.getByRole("combobox", { name: "Module" }).selectOption({ label: "Probabilités" });
  await expect(main).toContainText("Aucune réponse dans ce module pour l'instant.");
  await main.getByRole("combobox", { name: "Module" }).selectOption({ label: "Tous les modules" });

  // The weakest concept links to its glossary entry, which links to the pages that use it.
  const weak = page.getByTestId("statistics-weak");
  await expect(weak.getByRole("row")).toHaveCount(2);
  await expect(weak.getByRole("row").last()).toContainText("25 %");
  await weak.getByRole("link", { name: "Pivot", exact: true }).click();
  await expect(page).toHaveURL(/#\/glossaire\/pivot$/);
  await expect(main.getByRole("heading", { level: 2, name: "Pivot", exact: true })).toBeVisible();
  await expect(page.getByRole("list").getByRole("button", { name: "Pivot", exact: true })).toBeInViewport();
  await page.getByTestId("glossary-pages").getByRole("link", { name: "Pivot de Gauss" }).click();
  await expect(page).toHaveURL(/#\/m\/algebre\/pivot-gauss$/);
  // Once the page is shown, the visit is recorded: it is the one the home page offers to resume.
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Pivot de Gauss");

  // Reset asks first, then leaves the empty state; favourites are kept.
  await page.goto(`${ORIGIN}/#/statistiques`);
  await page.getByRole("button", { name: "Effacer les résultats" }).click();
  const dialog = page.getByRole("alertdialog");
  await expect(dialog).toContainText("Effacer les résultats d'entraînement ?");
  await dialog.getByRole("button", { name: "Annuler" }).click();
  await expect(page.getByTestId("statistics-table")).toBeVisible();
  await page.getByRole("button", { name: "Effacer les résultats" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Effacer" }).click();
  await expect(main).toContainText("Pas encore de résultats");
  await page.goto(`${ORIGIN}/#/`);
  await expect(page.getByTestId("home-resume")).toContainText("Pivot de Gauss");
  await expect(page.getByTestId("module-progress")).toHaveCount(0);
});

test("glossary: every entry, filtered by module, with the pages that use a term", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/glossaire`);
  const count = page.getByTestId("glossary-count");
  await expect(count).toHaveText(/^\d{3} termes$/);
  const all = Number((await count.textContent())!.split(" ")[0]);
  expect(all).toBeGreaterThanOrEqual(287);
  await page.getByRole("main").getByRole("combobox", { name: "Module" }).selectOption({ label: "Probabilités" });
  await expect(count).toHaveText(/^\d{2} termes$/);
  await expect(page.getByRole("list").getByRole("button", { name: "Pivot", exact: true })).toHaveCount(0);
  await page.getByLabel("Chercher un terme").fill("zzz");
  await expect(count).toHaveText("Aucun terme ne correspond.");

  // An entry has its own address; opening one that the filters hide clears them.
  await page.goto(`${ORIGIN}/#/glossaire/determinant`);
  await expect(page.getByRole("main").getByRole("heading", { level: 2, name: "Déterminant", exact: true })).toBeVisible();
  await expect(count).toHaveText(`${all} termes`);
  await expect(page.getByRole("list").getByRole("button", { name: "Déterminant", exact: true })).toHaveAttribute("aria-current", "true");
  await expect(page.getByTestId("glossary-pages").getByRole("link").first()).toBeVisible();
});

test("search covers pages, glossary and formula sheets, grouped, from the keyboard", async ({ page }) => {
  await page.goto(ORIGIN);
  const input = page.getByPlaceholder("Rechercher");
  await input.click();
  await input.fill("DETERMINANT");
  const results = page.getByRole("listbox", { name: "Résultats de la recherche" });
  await expect(results.getByRole("group", { name: "Pages" }).getByRole("option").first()).toContainText("Déterminant");
  await expect(results.getByRole("group", { name: "Glossaire" }).getByRole("option").first()).toBeVisible();
  await expect(results.getByRole("group", { name: "Formulaires" }).getByRole("option")).toContainText(["Formulaire du déterminant"]);

  // The arrows cross the groups; Entrée opens the result under the cursor.
  const selected = results.locator('[role="option"][aria-selected="true"]');
  await expect(selected).toHaveCount(1);
  const pages = await results.getByRole("group", { name: "Pages" }).getByRole("option").count();
  for (let i = 0; i < pages; i++) await page.keyboard.press("ArrowDown");
  await expect(results.getByRole("group", { name: "Glossaire" }).locator('[aria-selected="true"]')).toHaveCount(1);
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#\/glossaire\/[a-z0-9-]+$/);

  // A formula sheet opens on its page; closing it cleans the address.
  await input.click();
  await input.fill("formulaire du determinant");
  await results.getByRole("group", { name: "Formulaires" }).getByRole("option").first().click();
  await expect(page).toHaveURL(/#\/m\/algebre\/determinant\?formulaire=1$/);
  await expect(page.getByTestId("formula-sheet")).toBeVisible();
  // Retried: right after the click, the search field may still be giving up the keyboard.
  await expect(async () => {
    await page.keyboard.press("Escape");
    await expect(page.getByTestId("formula-sheet")).toHaveCount(0, { timeout: 1000 });
  }).toPass();
  await expect(page).toHaveURL(/#\/m\/algebre\/determinant$/);

  await input.click();
  await input.fill("zzzqqq");
  await expect(page.getByText("Aucun résultat pour « zzzqqq ».")).toBeVisible();
});

/** The desktop bridge, as the update notice sees it. The web build has none and never checks. */
async function withBridge(page: Page, answer: "newer" | "same" | "offline") {
  await page.addInitScript((kind) => {
    const state = window as unknown as { szpmathDesktop: unknown; asked: number; opened: number };
    state.asked = 0;
    state.opened = 0;
    state.szpmathDesktop = {
      platform: "test",
      latestVersion: async () => {
        state.asked += 1;
        if (kind === "offline") throw new Error("offline");
        return kind === "newer" ? "99.0.0" : "0.0.1";
      },
      openReleases: async () => { state.opened += 1; },
    };
  }, answer);
}
const counter = (page: Page, name: "asked" | "opened") => page.evaluate((key) => (window as unknown as Record<string, number>)[key], name);

test("update notice: shown once a newer version exists, asked once a day, dismissable", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await withBridge(page, "newer");
  await page.goto(ORIGIN);
  const notice = page.getByTestId("update-notice");
  await expect(notice).toContainText("SZPMath 99.0.0 est disponible.");
  expect(await counter(page, "asked")).toBe(1);
  await notice.getByRole("button", { name: "Voir la nouvelle version" }).click();
  expect(await counter(page, "opened")).toBe(1);

  // The same day: the notice is still there, and nothing is asked again.
  await page.reload();
  await expect(notice).toBeVisible();
  expect(await counter(page, "asked")).toBe(0);

  await notice.getByRole("button", { name: "Ne plus signaler cette version" }).click();
  await expect(notice).toHaveCount(0);
  await page.reload();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(notice).toHaveCount(0);
  expect(errors).toEqual([]);
});

test("update notice: silent when offline or up to date, and never asked when turned off", async ({ page, context }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await withBridge(page, "offline");
  await page.goto(ORIGIN);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect.poll(() => counter(page, "asked")).toBe(1);
  await expect(page.getByTestId("update-notice")).toHaveCount(0);

  // The switch is in the settings of the desktop app.
  await page.goto(`${ORIGIN}/#/reglages`);
  const toggle = page.getByRole("switch", { name: "Signaler les nouvelles versions" });
  await expect(toggle).toBeChecked();
  await toggle.click();
  await expect(toggle).not.toBeChecked();
  expect(errors).toEqual([]);

  // Turned off, with a check long overdue: nothing is asked.
  const off = await context.newPage();
  await withBridge(off, "newer");
  await off.addInitScript(() => localStorage.setItem("szpmath", JSON.stringify({ state: { welcomeSeen: true, updateCheck: false, updateCheckedAt: 0 }, version: 1 })));
  await off.goto(ORIGIN);
  await expect(off.getByRole("heading", { level: 1 })).toBeVisible();
  await off.waitForTimeout(500);
  expect(await counter(off, "asked")).toBe(0);
  await expect(off.getByTestId("update-notice")).toHaveCount(0);

  // Up to date: asked, nothing shown.
  const same = await context.newPage();
  await withBridge(same, "same");
  await same.addInitScript(() => localStorage.setItem("szpmath", JSON.stringify({ state: { welcomeSeen: true, updateCheck: true, updateCheckedAt: 0 }, version: 1 })));
  await same.goto(ORIGIN);
  await expect.poll(() => counter(same, "asked")).toBe(1);
  await expect(same.getByTestId("update-notice")).toHaveCount(0);
});

test("the web build has no update setting and makes no request outside its origin", async ({ page }) => {
  const outside: string[] = [];
  page.on("request", (request) => {
    if (!request.url().startsWith(ORIGIN) && !/^(data|blob):/.test(request.url())) outside.push(request.url());
  });
  await page.goto(`${ORIGIN}/#/reglages`);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Réglages");
  await expect(page.getByRole("switch", { name: "Signaler les nouvelles versions" })).toHaveCount(0);
  await page.goto(`${ORIGIN}/#/`);
  await expect(page.getByTestId("home-welcome")).toBeVisible();
  expect(outside).toEqual([]);
});

test("the new screens fit a 1280×680 window without sideways scrolling", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 680 });
  await seed(page, VISITED, ATTEMPTS);
  for (const route of ["", "statistiques", "glossaire/pivot", "reglages"]) {
    await page.goto(`${ORIGIN}/#/${route}`);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const overflow = await page.getByRole("main").evaluate((main) => {
      const scroller = main.firstElementChild!;
      return scroller.scrollWidth - scroller.clientWidth;
    });
    expect(overflow, route || "home").toBeLessThanOrEqual(0);
  }
});

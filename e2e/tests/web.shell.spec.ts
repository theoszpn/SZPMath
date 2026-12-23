// Milestone 2: navigation, shortcuts, themes and colour contrast of the shell.
import { expect, test, type Page } from "@playwright/test";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const app = (page: Page) => page.locator("[data-sidebar]");

test.beforeEach(async ({ page }) => {
  await page.goto(ORIGIN);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
});

test("home lists the seven modules and opens one", async ({ page }) => {
  const cards = page.getByTestId("module-card");
  await expect(cards).toHaveCount(7);
  await cards.first().click();
  await expect(page).toHaveURL(/#\/m\/algebre\/calcul-matriciel$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Calcul matriciel");
});

test("the pill bar switches pages and the module is remembered", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/analyse/derivation`);
  await page.locator(".pill-nav").getByRole("link", { name: "Limites" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Limites");
  await page.getByRole("link", { name: "Algèbre linéaire" }).click();
  await page.getByRole("link", { name: "Analyse", exact: true }).click();
  await expect(page).toHaveURL(/#\/m\/analyse\/limites$/);
});

test("search finds a page from the keyboard", async ({ page }) => {
  // The shortcut is retried: a freshly loaded page may not have keyboard focus yet.
  await expect(async () => {
    await page.keyboard.press("Control+k");
    await expect(page.getByPlaceholder("Rechercher")).toBeFocused({ timeout: 500 });
  }).toPass();
  await page.keyboard.type("echelon");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#\/m\/algebre\/pivot-gauss$/);
});

test("Tab only moves the focus, even with nothing focused; Ctrl+B folds the sidebar", async ({ page }) => {
  await expect(app(page)).toHaveAttribute("data-sidebar", "open");
  // Retried: a freshly loaded page may not have keyboard focus yet.
  await expect(async () => {
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
    await page.keyboard.press("Tab");
    expect(await page.evaluate(() => document.activeElement !== document.body)).toBe(true);
  }).toPass();
  await expect(app(page)).toHaveAttribute("data-sidebar", "open");
  await page.keyboard.press("Control+b");
  await expect(app(page)).toHaveAttribute("data-sidebar", "rail");
  await page.keyboard.press("Control+b");
  await expect(app(page)).toHaveAttribute("data-sidebar", "open");
});

test("Escape closes what is open, then asks before going back to the home page", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/galerie`);
  await page.getByRole("button", { name: "Popover" }).click();
  await expect(page.getByRole("dialog", { name: "Exemple" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog", { name: "Exemple" })).toBeHidden();

  await page.goto(`${ORIGIN}/#/m/algebre/pivot-gauss`);
  await page.keyboard.press("Escape");
  const dialog = page.getByRole("alertdialog");
  await expect(dialog).toContainText(/Retour à l'accueil\s\?/);
  await dialog.getByRole("button", { name: "Retour à l'accueil" }).click();
  await expect(page).toHaveURL(/#\/$/);
});

test("favourites and recents appear in the sidebar", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/probabilites/lois-continues`);
  await page.getByRole("button", { name: "Ajouter aux favoris" }).click();
  const sidebar = page.getByRole("navigation", { name: "Menu" });
  await expect(sidebar.getByRole("link", { name: "Lois continues" })).toHaveCount(2);
});

test("the theme setting switches to dark and persists", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/reglages`);
  await page.getByRole("radio", { name: "Sombre" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

test("text colours meet WCAG AA contrast in both themes and every module", async ({ page }) => {
  const failures = await page.evaluate(() => {
    const probe = document.createElement("div");
    document.body.appendChild(probe);
    const rgba = (value: string, scope: HTMLElement): [number, number, number, number] => {
      scope.style.color = value;
      const [r, g, b, a = "1"] = getComputedStyle(scope).color.match(/[\d.]+/g) ?? [];
      const srgb = getComputedStyle(scope).color.startsWith("color(srgb");
      const k = srgb ? 255 : 1;
      return [Number(r) * k, Number(g) * k, Number(b) * k, Number(a)];
    };
    const over = (top: number[], bottom: number[]) => top.slice(0, 3).map((c, i) => c! * top[3]! + bottom[i]! * (1 - top[3]!));
    const luminance = (c: number[]) => {
      const [r, g, b] = c.map((v) => { const s = v! / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; });
      return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
    };
    const ratio = (a: number[], b: number[]) => { const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x); return (hi! + 0.05) / (lo! + 0.05); };
    const out: string[] = [];
    const check = (label: string, scope: HTMLElement, text: string, layers: string[], minimum: number) => {
      let bg = rgba(layers[0]!, scope).slice(0, 3);
      for (const layer of layers.slice(1)) bg = over(rgba(layer, scope), bg);
      const fg = over(rgba(text, scope), bg);
      const value = ratio(fg, bg);
      if (value < minimum) out.push(`${label}: ${value.toFixed(2)} < ${minimum}`);
    };
    for (const theme of ["light", "dark"]) {
      document.documentElement.dataset["theme"] = theme;
      for (const surface of ["--color-window", "--color-surface", "--color-surface-raised", "--color-sidebar"]) {
        check(`${theme} text on ${surface}`, probe, "var(--color-text)", [`var(${surface})`], 7);
        check(`${theme} secondary on ${surface}`, probe, "var(--color-text-secondary)", [`var(${surface})`], 4.5);
        // Tertiary text is used for small labels and hints (section titles, field hints): it is read, so it meets AA too.
        check(`${theme} tertiary on ${surface}`, probe, "var(--color-text-tertiary)", [`var(${surface})`], 4.5);
      }
      for (const role of ["success", "warning", "danger"]) check(`${theme} ${role} ink on tint`, probe, `var(--ink-${role})`, ["var(--color-surface)", `var(--tint-${role})`], 4.5);
      for (const module of ["", "algebre", "analyse", "stat-descriptive", "probabilites", "stat-inferentielle", "optimisation", "modeles-apprentissage"]) {
        const scope = document.createElement("div");
        if (module) scope.dataset["module"] = module; else scope.dataset["accent"] = "brand";
        probe.appendChild(scope);
        const name = `${theme} ${module || "brand"}`;
        check(`${name} on-accent on accent`, scope, "var(--on-accent)", ["var(--accent)"], 4.5);
        check(`${name} on-accent on solid accent`, scope, "var(--on-accent)", ["var(--accent-solid)"], 4.5);
        check(`${name} ink on tint`, scope, "var(--accent-ink)", ["var(--color-surface)", "var(--accent-tint-strong)"], 4.5);
        check(`${name} ink on surface`, scope, "var(--accent-ink)", ["var(--color-surface)"], 4.5);
      }
    }
    probe.remove();
    return out;
  });
  expect(failures).toEqual([]);
});

test("the size of a matrix is set from the grid or by typing", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/galerie`);
  const system = page.getByRole("group", { name: "Système" });
  await expect(system.locator("input")).toHaveCount(12);
  await page.getByRole("button", { name: "Taille de la matrice" }).first().click();
  await page.getByRole("button", { name: "2 × 4", exact: true }).click();
  await expect(system.locator("input")).toHaveCount(10);
  await page.getByRole("button", { name: "Taille de la matrice" }).first().click();
  await page.getByRole("dialog", { name: "Taille de la matrice" }).getByRole("textbox", { name: "Lignes", exact: true }).fill("5");
  await expect(system.locator("input")).toHaveCount(25);
  // The right-hand side column is kept when the size changes.
  await expect(system.locator('[data-cell="0,4"]')).toHaveValue("3");
});

/** Contrast between an element's text and its own background, which must be opaque. */
const contrast = (element: Element) => {
  const parse = (value: string) => value.match(/[\d.]+/g)!.map(Number);
  const style = getComputedStyle(element);
  const [text, background] = [parse(style.color), parse(style.backgroundColor)];
  if ((background[3] ?? 1) < 1) return 0;
  const luminance = (c: number[]) => {
    const [r, g, b] = c.slice(0, 3).map((v) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
  };
  const [high, low] = [luminance(text), luminance(background)].sort((x, y) => y - x);
  return (high! + 0.05) / (low! + 0.05);
};

test("dropdowns stay readable in the dark theme", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/reglages`);
  await page.getByRole("radio", { name: "Sombre" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  for (const list of [page.locator("select").first(), page.locator("option").first()]) {
    expect(await list.evaluate(contrast)).toBeGreaterThanOrEqual(4.5);
  }
  await page.goto(`${ORIGIN}/#/galerie`);
  await page.getByRole("button", { name: "Popover" }).click();
  expect(await page.getByRole("dialog", { name: "Exemple" }).evaluate(contrast)).toBeGreaterThanOrEqual(4.5);
});

const MODULES = {
  algebre: "calcul-matriciel",
  analyse: "traceur",
  "stat-descriptive": "tableaux-graphiques",
  probabilites: "denombrement",
  "stat-inferentielle": "estimation",
  optimisation: "modelisation",
  "modeles-apprentissage": "regression-simple",
};

test("every page of every module is in the top bar at common widths", async ({ page }) => {
  for (const width of [1280, 1440]) {
    await page.setViewportSize({ width, height: 800 });
    for (const [module, id] of Object.entries(MODULES)) {
      await page.goto(`${ORIGIN}/#/m/${module}/${id}`);
      await expect(app(page)).toHaveAttribute("data-sidebar", "open");
      await expect(page.locator(".pill-nav")).toBeVisible();
      await expect(page.getByRole("button", { name: /autres? pages? du module/ }), `${module} at ${width}`).toHaveCount(0);
      const spare = await page.locator(".pill-nav").evaluate((nav) => nav.parentElement!.clientWidth - nav.scrollWidth);
      expect(spare, `${module} at ${width}`).toBeGreaterThanOrEqual(0);
    }
  }
});

test("in a narrow window the other pages are announced with their count", async ({ page }) => {
  await page.setViewportSize({ width: 900, height: 800 });
  await page.goto(`${ORIGIN}/#/m/algebre/calcul-matriciel`);
  const more = page.getByRole("button", { name: /^\+ \d+ pages : autres pages du module$/ });
  await expect(more).toHaveText(/^\+ \d+ pages$/);
  await more.click();
  await page.getByRole("dialog", { name: "Autres pages du module" }).getByRole("button", { name: "Diagonalisation" }).click();
  await expect(page).toHaveURL(/#\/m\/algebre\/diagonalisation$/);
  await expect(page.locator(".pill-nav").getByRole("link", { name: "Diagonalisation" })).toBeVisible();
});

test("the home page is called Accueil, and one decimal is written in the singular", async ({ page }) => {
  await page.getByRole("navigation", { name: "Menu" }).getByRole("link", { name: "Accueil" }).click();
  await expect(page).toHaveURL(/#\/$/);
  await page.goto(`${ORIGIN}/#/reglages`);
  const options = page.getByRole("combobox", { name: "Valeurs" }).locator("option");
  await expect(options.first()).toHaveText("1 décimale");
  await expect(options.nth(1)).toHaveText("2 décimales");
});

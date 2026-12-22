// UI/UX pass, remaining shared-layer defects: one assertion per defect that was found and fixed.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const SMALL = { width: 1280, height: 680 };
const LARGE = { width: 1920, height: 1080 };
const explanation = (page: Page) => page.getByTestId("explanation");
const slot = (page: Page) => page.getByTestId("pinned-slot");

async function open(page: Page, route: string): Promise<void> {
  await page.goto(`${ORIGIN}/#/m/${route}`);
  await engineReady(page);
}

async function example(page: Page, route: string, name: string): Promise<void> {
  await open(page, route);
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible({ timeout: 30_000 });
}

/** The height on screen of the numbers written on a drawing. */
const tickSize = (page: Page) =>
  slot(page).locator("svg text").filter({ hasText: /^-?\d/ }).first().evaluate((node) => node.getBoundingClientRect().height);

test.describe("the pinned drawing", () => {
  test("has its own column beside the text on a wide window", async ({ page }) => {
    await page.setViewportSize(LARGE);
    await example(page, "analyse/etude-fonction", "Polynôme : un maximum et un minimum");
    await expect(explanation(page)).toHaveAttribute("data-layout", "side");
    const [figure, text] = [await slot(page).getByTestId("plane").boundingBox(), await explanation(page).locator("[data-step] p").first().boundingBox()];
    expect(figure!.x).toBeGreaterThanOrEqual(text!.x + text!.width);
    expect(figure!.width).toBeGreaterThan(400);
    // Sentences keep their reading width; the drawing stays in view at the end of the explanation.
    expect(text!.width).toBeLessThan(720);
    await explanation(page).locator('[data-phase="conclusion"]').scrollIntoViewIfNeeded();
    await expect(slot(page).getByTestId("plane")).toBeInViewport();
    expect(await tickSize(page)).toBeGreaterThan(10);
  });

  test("is limited in height above the text on a small window, and folds to one line", async ({ page }) => {
    await page.setViewportSize(SMALL);
    await example(page, "analyse/etude-fonction", "Polynôme : un maximum et un minimum");
    await expect(explanation(page)).toHaveAttribute("data-layout", "top");
    const open = (await slot(page).boundingBox())!.height;
    expect(open).toBeLessThan(SMALL.height * 0.36);
    // Its numbers do not shrink with the window: they are sized from the width of the drawing.
    expect(await tickSize(page)).toBeGreaterThan(9.5);
    await page.setViewportSize({ width: 1280, height: 560 });
    expect(await tickSize(page)).toBeGreaterThan(9.5);
    await page.setViewportSize(SMALL);
    await slot(page).getByRole("button", { name: "Réduire le graphique" }).click();
    await expect(slot(page).getByTestId("plane")).toBeHidden();
    await expect(slot(page)).toContainText("Graphique");
    expect((await slot(page).boundingBox())!.height).toBeLessThan(48);
    await slot(page).getByRole("button", { name: "Afficher le graphique" }).click();
    await expect(slot(page).getByTestId("plane")).toBeVisible();
  });

  test("shows the drawing of the step being read when there are several", async ({ page }) => {
    await page.setViewportSize(SMALL);
    await example(page, "optimisation/programmation-lineaire", "Maximum à l'intersection de deux contraintes");
    const count = page.getByTestId("pinned-count");
    await expect(count).toHaveText("1 / 2");
    await expect(slot(page).locator("[data-drawing]:not([hidden])").locator('line[data-role="level"]')).toHaveCount(0);
    await explanation(page).locator('[data-phase="conclusion"]').scrollIntoViewIfNeeded();
    await expect(count).toHaveText("2 / 2");
    await expect(slot(page).locator("[data-drawing]:not([hidden])").locator('line[data-role="level"]')).toHaveCount(1);
    // The reader can also go from one to the other.
    await slot(page).getByRole("button", { name: "Graphique précédent" }).click();
    await expect(count).toHaveText("1 / 2");
    await expect(slot(page).getByRole("button", { name: "Graphique précédent" })).toBeDisabled();
  });

  test("gives each constraint line its own colour, shared with its legend entry", async ({ page }) => {
    await page.setViewportSize(LARGE);
    await example(page, "optimisation/programmation-lineaire", "Trois contraintes, une ressource en trop");
    const drawing = slot(page).locator("[data-drawing]:not([hidden])");
    const lines = drawing.locator('line[data-role="constraint"]');
    const colours = await lines.evaluateAll((nodes) => nodes.map((node) => getComputedStyle(node).stroke));
    expect(colours.length).toBe(3);
    expect(new Set(colours).size).toBe(3);
    const swatches = await drawing.getByTestId("plane-legend").locator("[data-tone]").evaluateAll((nodes) => nodes.map((node) => getComputedStyle(node).borderTopColor));
    expect(swatches).toEqual(colours);
  });
});

test("on a wide window a table may be wider than the sentences, which keep their measure", async ({ page }) => {
  await page.setViewportSize(LARGE);
  await example(page, "stat-descriptive/tableaux-graphiques", "Des durées en classes inégales");
  const article = (await explanation(page).boundingBox())!.width;
  expect(article).toBeGreaterThan(1000);
  const widths = await explanation(page).locator("[data-step] p").evaluateAll((nodes) => nodes.map((node) => node.getBoundingClientRect().width));
  expect(Math.max(...widths)).toBeLessThan(720);
});

test("a bar chart has room above its tallest bar and a title one can read", async ({ page }) => {
  await example(page, "stat-descriptive/tableaux-graphiques", "Des valeurs et leurs effectifs");
  const chart = explanation(page).locator('[data-chart="bars"]').first();
  await expect(chart.locator("figcaption")).toBeVisible();
  await expect(chart.locator("figcaption")).not.toBeEmpty();
  const [tallest, frame] = await chart.locator("svg").evaluate((svg) => {
    const tops = [...svg.querySelectorAll("rect")].map((bar) => bar.getBoundingClientRect().top);
    const lines = [...svg.querySelectorAll("line")].map((line) => line.getBoundingClientRect().top);
    return [Math.min(...tops), Math.min(...lines)];
  });
  expect(tallest - frame!).toBeGreaterThan(4);
});

test("the numbers of an axis are never cut by the edge of the drawing", async ({ page }) => {
  await page.setViewportSize(LARGE);
  await example(page, "optimisation/descente-gradient-2d", "Quatre itérations vers le minimum");
  const cut = await page.getByTestId("plane").first().evaluate((figure) => {
    const box = figure.querySelector("svg")!.getBoundingClientRect();
    return [...figure.querySelectorAll("svg text")].filter((text) => text.getBoundingClientRect().left < box.left - 0.5 || text.getBoundingClientRect().right > box.right + 0.5).length;
  });
  expect(cut).toBe(0);
});

test("the two secondary buttons of the form stay together when the main label is long", async ({ page }) => {
  await page.setViewportSize(SMALL);
  await open(page, "algebre/diagonalisation");
  const [examples, clear] = [await page.getByRole("button", { name: "Exemples" }).boundingBox(), await page.getByRole("button", { name: "Effacer" }).boundingBox()];
  expect(Math.abs(examples!.y - clear!.y)).toBeLessThan(6);
});

test("a segmented control is one Tab stop and the arrow keys move the choice", async ({ page }) => {
  await open(page, "optimisation/programmation-lineaire");
  const group = page.getByRole("radiogroup", { name: "Objectif" });
  await expect(group.locator('[role="radio"][tabindex="0"]')).toHaveCount(1);
  await group.getByRole("radio", { name: "Maximiser" }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(group.getByRole("radio", { name: "Minimiser" })).toBeChecked();
  await expect(group.getByRole("radio", { name: "Minimiser" })).toBeFocused();
  await page.keyboard.press("ArrowLeft");
  await expect(group.getByRole("radio", { name: "Maximiser" })).toBeChecked();
  await page.keyboard.press("Tab");
  await expect(group.getByRole("radio", { name: "Minimiser" })).not.toBeFocused();
  // No label leaves its segment.
  const spill = await page.locator('[role="radiogroup"] [role="radio"]').evaluateAll((nodes) => nodes.filter((node) => node.scrollWidth > node.clientWidth + 1).length);
  expect(spill).toBe(0);
});

test.describe("the data table", () => {
  test("keeps the buttons of the form in view with many rows, and names its cells", async ({ page }) => {
    await page.setViewportSize(SMALL);
    await example(page, "modeles-apprentissage/regression-logistique", "Une variable, seuil 0,5");
    const table = page.getByRole("table", { name: "Données" });
    for (let i = 0; i < 14; i++) await page.getByRole("button", { name: "Ajouter une ligne" }).click();
    await expect(table.locator("tbody tr")).toHaveCount(20);
    const box = page.getByTestId("table-scroll");
    expect(await box.evaluate((node) => node.scrollHeight > node.clientHeight)).toBe(true);
    expect((await box.boundingBox())!.height).toBeLessThan(SMALL.height / 2);
    // The buttons that run the page stay in view wherever the form is scrolled.
    await expect(page.getByTestId("solve")).toBeInViewport({ ratio: 1 });
    await table.locator('[data-cell="0,0"]').scrollIntoViewIfNeeded();
    await expect(page.getByTestId("solve")).toBeInViewport({ ratio: 1 });
    // A cell is called by its column and its row; the buttons that remove a row are not Tab stops.
    const first = table.locator('[data-cell="0,0"]');
    await expect(first).toHaveAccessibleName("Ligne 1, colonne 1");
    await expect(first).toHaveAccessibleDescription(/x/);
    await expect(table.locator("tbody button").first()).toHaveAttribute("tabindex", "-1");
    await first.focus();
    await page.keyboard.press("Tab");
    await expect(table.locator('[data-cell="0,1"]')).toBeFocused();
  });

  test("moves between cells with the arrow keys and removes a row from the keyboard", async ({ page }) => {
    await example(page, "modeles-apprentissage/regression-logistique", "Une variable, seuil 0,5");
    const table = page.getByRole("table", { name: "Données" });
    const cell = (r: number, c: number) => table.locator(`[data-cell="${r},${c}"]`);
    // The caret is placed directly: Home and End do not move it in a field on macOS.
    const caret = (r: number, c: number, at: "start" | "end") =>
      cell(r, c).evaluate((node: HTMLInputElement, where) => {
        const index = where === "start" ? 0 : node.value.length;
        node.setSelectionRange(index, index);
      }, at);
    await cell(1, 0).focus();
    await caret(1, 0, "end");
    await page.keyboard.press("ArrowRight");
    await expect(cell(1, 1)).toBeFocused();
    await caret(1, 1, "start");
    await page.keyboard.press("ArrowLeft");
    await expect(cell(1, 0)).toBeFocused();
    await page.keyboard.press("ArrowDown");
    await expect(cell(2, 0)).toBeFocused();
    await page.keyboard.press("Control+Delete");
    await expect(table.locator("tbody tr")).toHaveCount(5);
    await expect(cell(2, 0)).toBeFocused();
    await expect(cell(2, 0)).toHaveValue("4");
  });

  test("says which row and column were refused", async ({ page }) => {
    await example(page, "modeles-apprentissage/regression-logistique", "Une variable, seuil 0,5");
    const table = page.getByRole("table", { name: "Données" });
    await table.locator('[data-cell="2,1"]').fill("2");
    await page.getByTestId("solve").click();
    const where = page.getByTestId("refused-cell");
    await expect(where).toContainText("ligne 3, colonne");
    await expect(where.locator(".katex")).toBeVisible();
    await expect(table.locator('[data-cell="2,1"]')).toHaveAttribute("aria-invalid", "true");
  });

  test("shows three variables and the answer without scrolling sideways", async ({ page }) => {
    await page.setViewportSize(SMALL);
    await example(page, "modeles-apprentissage/regression-multiple", "Trois variables, dont deux très liées");
    const over = await page.getByTestId("table-scroll").evaluate((node) => node.scrollWidth - node.clientWidth);
    expect(over).toBeLessThanOrEqual(1);
  });
});

test("a detail that leads to a result is read before it", async ({ page }) => {
  await example(page, "algebre/applications-lineaires", "Noyau de dimension 1");
  const order = await explanation(page).locator('[data-kind="applin.kernel"]').evaluate((step) => {
    const detail = step.querySelector("details");
    const basis = [...step.querySelectorAll(":scope > p")].at(-1);
    return detail && basis ? detail.compareDocumentPosition(basis) & Node.DOCUMENT_POSITION_FOLLOWING : -1;
  });
  expect(order).toBe(4);
});

test("a zone that scrolls shows where the keyboard is", async ({ page }) => {
  await open(page, "algebre/determinant");
  // The keyboard was used last: a focus set from here counts as a keyboard focus.
  await page.keyboard.press("Shift");
  for (const selector of ["nav [data-scroll]", "main [data-scroll]"]) {
    const zone = page.locator(selector).first();
    await zone.evaluate((node: HTMLElement) => {
      node.tabIndex = node.tabIndex < 0 ? 0 : node.tabIndex;
      node.focus();
    });
    expect(await zone.evaluate((node) => getComputedStyle(node).boxShadow), selector).toContain("inset");
  }
});

test("the gallery shows its formulas without scrolling and its token names whole", async ({ page }) => {
  await page.setViewportSize(SMALL);
  await page.goto(`${ORIGIN}/#/galerie`);
  await expect(page.locator('[data-gallery-section="Formules"]')).toBeVisible();
  const scrolling = await page.locator('[data-gallery-section="Formules"] *').evaluateAll((nodes) => nodes.filter((node) => node.clientWidth > 0 && node.scrollWidth > node.clientWidth + 1 && !node.closest(".katex")).length);
  expect(scrolling).toBe(0);
  const cut = await page.locator('[data-gallery-section="Couleurs"] span').evaluateAll((nodes) => nodes.filter((node) => getComputedStyle(node).textOverflow === "ellipsis").length);
  expect(cut).toBe(0);
  const tree = page.getByTestId("tree");
  await expect(tree).toBeVisible();
  await expect(tree.locator("[data-node][data-marked]")).toHaveCount(3);
});

test.describe("transformations", () => {
  test.beforeEach(async ({ page }) => {
    await open(page, "algebre/transformations");
  });

  test("its examples look like buttons and its two grids have different samples", async ({ page }) => {
    const button = page.getByRole("button", { name: "Étirement", exact: true });
    await expect(page.getByText("Quadrillage de départ")).toBeVisible();
    expect(await button.evaluate((node) => parseFloat(getComputedStyle(node).borderTopWidth))).toBeGreaterThan(0);
    const samples = await page.locator('[data-tone="before"], [data-tone="after"]').evaluateAll((nodes) =>
      nodes.filter((node) => node.tagName === "SPAN" && node.childElementCount === 0).map((node) => {
        const line = getComputedStyle(node, "::after");
        return `${line.borderTopColor} ${line.borderTopWidth}`;
      }),
    );
    expect(samples.length).toBe(2);
    expect(samples[0]).not.toBe(samples[1]);
  });

  test("the name of a vector is not written on a kept direction", async ({ page }) => {
    await page.getByRole("button", { name: "Étirement", exact: true }).click();
    const dashed = page.locator('g[data-tone="direction"] line');
    await expect(dashed).not.toHaveCount(0);
    await expect(async () => {
      const apart = await page.locator("svg").filter({ has: dashed }).evaluate((svg) => {
        const lines = [...svg.querySelectorAll('g[data-tone="direction"] line')].map((line) => line.getBoundingClientRect());
        const names = [...svg.querySelectorAll("text")].filter((text) => /f\(/.test(text.textContent ?? "")).map((text) => text.getBoundingClientRect());
        // A horizontal or vertical dashed line crosses no name.
        return names.every((name) => lines.every((line) => (line.height < 3 ? line.top < name.top + 1 || line.top > name.bottom - 1 : line.width < 3 ? line.left < name.left + 1 || line.left > name.right - 1 : true)));
      });
      expect(apart).toBe(true);
    }).toPass({ timeout: 8000 });
  });
});

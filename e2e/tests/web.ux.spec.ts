// UI/UX pass (shell and shared layer): one assertion per defect that was found and fixed.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const explanation = (page: Page) => page.getByTestId("explanation");
const inspector = (page: Page) => page.getByRole("complementary", { name: "Inspecteur" });

async function example(page: Page, route: string, name: string): Promise<void> {
  await page.goto(`${ORIGIN}/#/m/${route}`);
  await engineReady(page);
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

/** Elements that scroll sideways although nothing in them should: matrices, the explanation, the window. */
const sidewaysScroll = (page: Page) =>
  page.evaluate(() => {
    const over = (element: Element) => element.scrollWidth - element.clientWidth;
    const wraps = [...document.querySelectorAll('[data-testid="explanation"] [class*="matrixWrap"]')];
    return Math.max(over(document.documentElement), over(document.querySelector('[data-testid="explanation"]')!), ...wraps.map(over));
  });

test("the settings page shows the engine version once the engine is ready", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/reglages`);
  await engineReady(page);
  await expect(page.getByText(/Moteur de calcul\s: SymPy \d+\.\d+/)).toBeVisible();
});

test("a page opens with the keyboard in its first field, and Tab moves on from there", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/determinant`);
  await engineReady(page);
  const first = page.getByRole("group", { name: "Matrice A" }).getByRole("textbox").first();
  await expect(first).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(first).not.toBeFocused();
  await expect(page.locator("[data-sidebar]")).toHaveAttribute("data-sidebar", "open");
});

test("the glossary page gives the keyboard to its search field", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/glossaire`);
  await expect(page.getByPlaceholder("Chercher un terme")).toBeFocused();
});

test("a short definition with notation is typeset, in the inspector and in the glossary", async ({ page }) => {
  await example(page, "algebre/calcul-matriciel", "Puissance d'une matrice 2×2");
  await explanation(page).locator('[data-concept="puissance-de-matrice"]').first().click();
  const view = inspector(page).getByTestId("concept-view");
  await expect(view.locator("p").first().locator(".katex").first()).toBeVisible();
  await expect(view).not.toContainText("$");
  await page.goto(`${ORIGIN}/#/glossaire/puissance-de-matrice`);
  await expect(page.getByTestId("concept-view")).not.toContainText("$");
});

test("the inspector does not cover the word it explains", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 680 });
  await example(page, "algebre/determinant", "Avec un paramètre");
  // The last key word of the first line sits under the inspector's usual place.
  const words = explanation(page).locator("[data-concept]");
  for (const index of [0, 1]) {
    const word = words.nth(index);
    await word.click();
    await expect(inspector(page)).toBeVisible();
    const [a, b] = [await word.boundingBox(), await inspector(page).boundingBox()];
    const apart = a!.x + a!.width <= b!.x || b!.x + b!.width <= a!.x || a!.y + a!.height <= b!.y || b!.y + b!.height <= a!.y;
    expect(apart, `key word ${index} is hidden by the inspector`).toBe(true);
    await page.keyboard.press("Escape");
  }
});

test("French punctuation never starts a line: the space before it does not break", async ({ page }) => {
  await example(page, "algebre/pivot-gauss", "Une unique solution");
  const text = await explanation(page).evaluate((element) => element.textContent ?? "");
  expect(text).toContain("\u00a0:");
  expect(text).not.toMatch(/[^\s\u00a0] [;:?!](\s|$)/);
});

test("matrices with row operations beside them do not scroll", async ({ page }) => {
  for (const size of [{ width: 1280, height: 680 }, { width: 1920, height: 1080 }]) {
    await page.setViewportSize(size);
    await example(page, "algebre/pivot-gauss", "Une unique solution");
    expect(await sidewaysScroll(page)).toBeLessThanOrEqual(1);
  }
});

test("matrix entries stay on one line and fractions in a column do not touch", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 680 });
  await example(page, "algebre/diagonalisation", "Matrice symétrique, valeurs irrationnelles");
  const broken = await explanation(page).evaluate((element) => {
    const cells = [...element.querySelectorAll('[class*="matrixWrap"] [class*="cell"]')];
    return cells.filter((cell) => cell.scrollWidth > cell.clientWidth + 1 || cell.getBoundingClientRect().height > 1.6 * parseFloat(getComputedStyle(cell).fontSize) * 2).length;
  });
  expect(broken).toBe(0);
});

test("an answer that cannot be read is not called incorrect", async ({ page }) => {
  await example(page, "algebre/pivot-gauss", "Une unique solution");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const question = page.getByTestId("practice").locator("[data-question]").first();
  await question.getByTestId("validate").click();
  const feedback = question.locator("[data-unreadable]");
  await expect(feedback).toContainText("Réponse à revoir");
  await expect(feedback).not.toContainText("Incorrect");
  // An untouched matrix is an empty answer, not a malformed table.
  await expect(feedback).toContainText("Remplissez la matrice");
});

test("a visual page shows no button that could never work", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/transformations`);
  await engineReady(page);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Transformations 2D / 3D");
  await expect(page.getByRole("button", { name: "Formulaire" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Exporter" })).toHaveCount(0);
});

test("nothing leaves the window at the smallest size the desktop app allows", async ({ page }) => {
  await page.setViewportSize({ width: 1100, height: 640 });
  for (const route of ["", "glossaire", "statistiques", "reglages", "m/algebre/pivot-gauss", "m/algebre/transformations"]) {
    await page.goto(`${ORIGIN}/#/${route}`);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const excess = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(excess, route).toBeLessThanOrEqual(1);
  }
});

test("the outline leads to the conclusion and stays in view", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 680 });
  await example(page, "algebre/pivot-gauss", "Une unique solution");
  const outline = page.getByTestId("outline");
  await expect(outline).toHaveAccessibleName("Plan de l'explication");
  // The answer is stated before the explanation, and the first part is the one marked.
  await expect(page.getByTestId("top-result")).toContainText("unique solution");
  await expect(outline.locator("[aria-current]")).toHaveText("Échelonnement");
  const heading = explanation(page).locator('[data-phase="conclusion"] > h2');
  // The steps fade in one after the other: a heading still hidden cannot take the focus.
  await expect(heading).toBeVisible();
  await outline.getByRole("button", { name: "Conclusion" }).click();
  await expect(heading).toBeInViewport({ ratio: 1 });
  await expect(heading).toBeFocused();
  await expect(outline).toBeInViewport({ ratio: 0.9 });
  await expect(outline.locator("[aria-current]")).toHaveText("Conclusion");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await expect(outline).toHaveCount(0);
});

test("a bonus page labels its note Bonus, not Hors programme", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/modeles-apprentissage/bayes-naif`);
  await engineReady(page);
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("dialog", { name: "Exemples" }).getByRole("button").first().click();
  await expect(explanation(page)).toContainText("Ce chapitre est un bonus du cours.");
  await expect(explanation(page)).not.toContainText("Hors programme");
});

test("the verdict of a practice answer is brought into view in a small window", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 680 });
  await example(page, "algebre/pivot-gauss", "Une unique solution");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  await practice.getByRole("group", { name: "Votre matrice" }).getByRole("textbox").first().fill("7");
  await practice.getByTestId("validate").click();
  await expect(practice.locator("[data-verdict=incorrect]")).toBeInViewport({ ratio: 1 });
  await expect(practice.getByRole("status")).toContainText("Incorrect");
  // The statement stays with the question, however far the pane has scrolled.
  await expect(page.getByTestId("practice-statement")).toBeInViewport({ ratio: 0.9 });
});

test("the shortcuts are written down: on the main button and in the settings", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/determinant`);
  await expect(page.getByTestId("solve")).toHaveAttribute("title", /^(Ctrl|⌘)\+Entrée$/);
  await page.goto(`${ORIGIN}/#/reglages`);
  const list = page.getByTestId("shortcuts");
  await expect(list.getByRole("heading", { name: "Raccourcis clavier" })).toBeVisible();
  await expect(list.locator("kbd")).toHaveCount(13);
});

test("the key of the main button is written beside it on a wide window only", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 680 });
  await page.goto(`${ORIGIN}/#/m/analyse/descente-gradient`);
  await engineReady(page);
  await expect(page.getByTestId("key-hint")).toBeHidden();
  await page.setViewportSize({ width: 1920, height: 1080 });
  await page.reload();
  await engineReady(page);
  await expect(page.getByTestId("key-hint")).toBeVisible();
  // It never sends the other buttons to a second line.
  const [run, examples] = [await page.getByTestId("solve").boundingBox(), await page.getByRole("button", { name: "Exemples" }).boundingBox()];
  expect(Math.abs(run!.y + run!.height / 2 - (examples!.y + examples!.height / 2))).toBeLessThan(2);
});

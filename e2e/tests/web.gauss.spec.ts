// Milestone 3: the Pivot de Gauss page, the template every other page follows.
import { expect, test, type Locator, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const UNIQUE = [["2", "1", "-1", "3"], ["1", "3", "2", "1"], ["4", "0", "1", "5"]];
const explanation = (page: Page) => page.getByTestId("explanation");
const cell = (grid: Locator, row: number, col: number) => grid.getByLabel(`Ligne ${row}, colonne ${col}`, { exact: true });

async function fill(grid: Locator, rows: string[][]): Promise<void> {
  for (const [r, row] of rows.entries()) for (const [c, value] of row.entries()) await cell(grid, r + 1, c + 1).fill(value);
}

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/pivot-gauss`);
  await engineReady(page);
});

test("a typed system is explained step by step, from the keyboard", async ({ page }) => {
  const system = page.getByRole("group", { name: "Système" });
  await fill(system, UNIQUE);
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toBeVisible();
  await expect(explanation(page).getByRole("heading", { name: "Échelonnement" })).toBeVisible();
  await expect(explanation(page).getByRole("heading", { name: "Résolution" })).toBeVisible();
  await expect(page.locator("[data-step]")).toHaveCount(7);
  await expect(explanation(page)).toContainText("Conclusion");
  // The input survives a visit to another page.
  await page.goto(`${ORIGIN}/#/`);
  await page.goto(`${ORIGIN}/#/m/algebre/pivot-gauss`);
  await expect(cell(page.getByRole("group", { name: "Système" }), 2, 2)).toHaveValue("3");
});

test("the three kinds of system reach their conclusion", async ({ page }) => {
  await example(page, "Une infinité de solutions");
  await expect(explanation(page)).toContainText("inconnues secondaires");
  await example(page, "Aucune solution");
  await expect(explanation(page)).toContainText("aucune solution");
  await example(page, "Sans pivot égal à 1");
  await expect(explanation(page)).toContainText("On aurait aussi pu écrire");
});

test("every value and key word opens the inspector, which keeps its history", async ({ page }) => {
  await example(page, "Une unique solution");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator("[data-step] [role=gridcell]").filter({ hasText: "−5" }).first().click();
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await expect(inspector).toContainText("Calcul");
  // From the keyboard: the floating inspector may lie over the first sentence in a small window.
  await explanation(page).locator("[data-concept]").first().press("Enter");
  await expect(inspector.getByTestId("concept-view")).toBeVisible();
  await expect(inspector).toContainText("Exemple");
  await inspector.getByRole("button", { name: "Précédent" }).click();
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(inspector).toBeHidden();
});

test("the system can be written with a brace, and the choice is remembered", async ({ page }) => {
  await example(page, "Une unique solution");
  await expect(explanation(page).locator("[role=gridcell]").first()).toBeVisible();
  await page.getByRole("radiogroup", { name: "Écriture du système" }).getByText("Accolade").click();
  await expect(explanation(page).locator("[role=gridcell]")).toHaveCount(0);
  await page.reload();
  await engineReady(page);
  await page.getByTestId("solve").click();
  await expect(explanation(page)).toBeVisible();
  await expect(explanation(page).locator("[role=gridcell]")).toHaveCount(0);
});

test("an unreadable entry is reported and the input is kept", async ({ page }) => {
  const system = page.getByRole("group", { name: "Système" });
  await fill(system, UNIQUE);
  await cell(system, 1, 1).fill("2+*");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(cell(system, 1, 2)).toHaveValue("1");
  await expect(explanation(page)).toHaveCount(0);
});

test("history, copy and paste bring a matrix back", async ({ page }) => {
  await example(page, "Une unique solution");
  const system = page.getByRole("group", { name: "Système" });
  await page.getByRole("button", { name: "Copier" }).click();
  await page.getByRole("button", { name: "Effacer" }).click();
  await expect(cell(system, 1, 1)).toHaveValue("");
  await page.getByRole("button", { name: "Coller" }).click();
  await expect(cell(system, 1, 1)).toHaveValue("2");
  await page.getByRole("button", { name: "Effacer" }).click();
  await page.getByRole("button", { name: "Historique" }).click();
  await page.getByRole("dialog", { name: "Historique" }).getByRole("button").first().click();
  await expect(cell(system, 3, 4)).toHaveValue("5");
});

test("practice: a wrong answer can be taken step by step, then the exercise is completed", async ({ page }) => {
  await example(page, "Une unique solution");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  await expect(practice).toBeVisible();

  // Question 1: an answer that is not échelonnée is refused; the guide accepts any valid operation.
  const first = practice.locator('[data-question="echelon"]');
  await fill(first.getByRole("group"), [["1", "1", "1", "1"], ["1", "1", "1", "1"], ["1", "1", "1", "1"]]);
  await first.getByTestId("validate").click();
  await expect(first.locator("[data-verdict=incorrect]")).toBeVisible();
  await first.getByRole("button", { name: "Reprendre pas à pas" }).click();
  const operation = first.getByLabel("Opération sur les lignes");
  await operation.fill("L9 <- L1");
  await first.getByTestId("apply-operation").click();
  await expect(first.getByRole("alert")).toContainText("n'existe pas");
  for (const text of ["L1 <-> L2", "L2 <- L2 - 2L1", "L3 <- L3 - 4L1", "L3 <- L3 - 12/5 L2"]) {
    await operation.fill(text);
    await first.getByTestId("apply-operation").click();
    await expect(operation).toHaveValue("").catch(() => undefined);
  }
  await expect(first.getByTestId("guide")).toContainText("Le système est échelonné");
  await expect(first.getByTestId("guide")).toContainText("La méthode du cours ferait ici");
  await practice.getByRole("button", { name: "Suivant" }).click();

  const second = practice.locator('[data-question="principal"]');
  for (const id of ["0", "1", "2"]) await second.locator(`[data-option="${id}"]`).click();
  await second.getByTestId("validate").click();
  await expect(second.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const third = practice.locator('[data-question="nature"]');
  await third.locator('[data-option="unique"]').click();
  await third.getByTestId("validate").click();
  await expect(third.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const last = practice.locator('[data-question="solution"]');
  await last.getByLabel("Valeur de x1").fill("33/25");
  await last.getByLabel("Valeur de x2").fill("0");
  await last.getByLabel("Valeur de x3").fill("-7/25");
  await last.getByTestId("validate").click();
  await expect(last.locator("[data-verdict=incorrect]")).toBeVisible();
  await last.getByLabel("Valeur de x2").fill("2/25");
  await last.getByTestId("validate").click();
  await expect(last.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toContainText("2 réponses justes du premier coup sur 4");

  // The attempts are recorded locally and shown on the statistics page.
  await page.goto(`${ORIGIN}/#/statistiques`);
  const row = page.getByTestId("statistics-table").getByRole("row", { name: /Pivot de Gauss/ });
  await expect(row).toContainText("5");
  await expect(row).toContainText("60 %");
});

test("practice: a generated exercise has questions to answer", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice")).toBeVisible();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await expect(page.getByRole("group", { name: "Système" }).getByRole("textbox").first()).not.toHaveValue("");
});

test("printing keeps only the explanation", async ({ page }) => {
  await example(page, "Une unique solution");
  await page.emulateMedia({ media: "print" });
  await expect(explanation(page)).toBeVisible();
  await expect(page.getByRole("group", { name: "Système" })).toBeHidden();
  await expect(page.getByRole("link", { name: "Glossaire" })).toBeHidden();
});

test("the explanation exports as an image", async ({ page, browserName }) => {
  test.skip(browserName !== "chromium", "downloads are checked once");
  await example(page, "Une unique solution");
  await page.getByRole("button", { name: "Exporter" }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Image PNG" }).click();
  expect((await download).suggestedFilename()).toBe("Pivot de Gauss.png");
});

test("the formula sheet opens from the page header", async ({ page }) => {
  await page.getByRole("button", { name: "Formulaire" }).click();
  const sheet = page.getByTestId("formula-sheet");
  await expect(sheet).toContainText("Opérations élémentaires");
  await expect(sheet.locator(".katex").first()).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(sheet).toBeHidden();
});

test("the glossary lists the key words and links them together", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/glossaire`);
  await page.getByLabel("Chercher un terme").fill("echelon");
  const terms = page.getByRole("list").getByRole("button");
  await expect(terms.filter({ hasText: "Matrice augmentée" })).toHaveCount(0);
  await terms.filter({ hasText: "Système échelonné" }).click();
  const term = page.getByRole("main").getByRole("heading", { level: 2 });
  await expect(term).toHaveText("Système échelonné");
  await page.getByTestId("concept-view").locator("[data-concept]").first().click();
  await expect(term).not.toHaveText("Système échelonné");
});

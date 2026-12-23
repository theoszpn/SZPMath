// The Régression multiple page: the model page of the Modèles d'apprentissage module
// (data table, matrix method, quality of the model, prediction).
import { expect, test, type Locator, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");
const cell = (grid: Locator, row: number, col: number) => grid.getByLabel(`Ligne ${row}, colonne ${col}`, { exact: true });

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

async function fillMatrix(question: Locator, rows: string[][]): Promise<void> {
  const grid = question.getByRole("group");
  for (const [r, row] of rows.entries()) for (const [c, value] of row.entries()) await cell(grid, r + 1, c + 1).fill(value);
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/modeles-apprentissage/regression-multiple`);
  await engineReady(page);
});

test("an example is treated from the description to the prediction", async ({ page }) => {
  await example(page, "Deux variables, coefficients entiers");
  for (const title of ["Moyennes, variances et écarts-types", "Matrice de corrélation", "Écrire le modèle sous forme matricielle", "Calculer les matrices du système",
    "Inverser la matrice du système", "Calculer les coefficients", "Interpréter les coefficients", "Valeurs prédites et résidus", "Décomposer la variance et calculer R²",
    "Mesurer l'erreur", "Calculer une prévision"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="inv.determinant"]')).toContainText("234");
  await expect(explanation(page).locator('[data-kind="rm.residuals"] table tbody tr')).toHaveCount(7);
  await expect(explanation(page).locator('[data-kind="rm.residuals"]')).toContainText("La somme des résidus vaut");
  await expect(explanation(page).locator('[data-kind="rm.decomposition"]')).toContainText("On retrouve bien SST = SSR + SSE");
  await expect(explanation(page).locator('[data-kind="rm.decomposition"]')).toContainText("0,89");
  await expect(explanation(page).locator('[data-kind="rm.interpretation"]')).toContainText("toutes choses égales par ailleurs");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("Le modèle estimé par les moindres carrés est");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("37");
});

test("typed data with decimals, another divisor and an extrapolation", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Nombre de variables explicatives" }).getByText("1", { exact: true }).click();
  const table = page.getByRole("table", { name: "Données" });
  const rows = [["1,5", "4"], ["2", "5,5"], ["4", "8"], ["5", "11,5"]];
  for (const [r, row] of rows.entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByRole("radiogroup", { name: "Variance" }).getByText("Diviseur n − 1").click();
  await page.getByLabel("Valeur de x pour la prévision").fill("9");
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page).locator('[data-kind="rm.describe"]')).toContainText("comme dans les diapositives du cours");
  await expect(explanation(page).locator('[data-kind="rm.matrix_form"]')).toContainText("1,5");
  await expect(explanation(page).locator('[data-kind="rm.prediction"]')).toContainText("c'est une extrapolation");
  await expect(explanation(page).locator('[data-kind="rm.coefficients"]')).toContainText("Avec une seule variable explicative");
});

test("the inspector opens on a fitted value and on a key word", async ({ page }) => {
  await example(page, "Deux variables, coefficients entiers");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="rm.residuals"] table tbody tr').first().locator("[data-v]").nth(1).click();
  await expect(inspector.getByTestId("value-view")).toContainText("Valeur prédite");
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
  await explanation(page).locator('[data-concept="equations-normales"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("les sommes des");
});

test("special cases end with an explained result", async ({ page }) => {
  await example(page, "Trois variables, dont deux très liées");
  await expect(explanation(page).locator('[data-kind="rm.correlation"]')).toContainText("fortement liées entre elles");
  await expect(explanation(page).locator('[data-kind="rm.inverse"]')).toContainText("on prend l'inverse donnée par un logiciel");
  await example(page, "Deux variables, coefficients non entiers");
  await expect(explanation(page).locator('[data-kind="rm.coefficients"]')).toContainText("Avec des coefficients arrondis");
  const table = page.getByRole("table", { name: "Données" });
  for (let r = 1; r <= 7; r += 1) await table.getByLabel(`Ligne ${r}, colonne 2`, { exact: true }).fill("4");
  await page.getByTestId("solve").click();
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("Les coefficients ne peuvent pas être estimés");
});

test("practice: the matrix of the system, the coefficients, the fit, the prediction", async ({ page }) => {
  await example(page, "Deux variables, coefficients entiers");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const xtx = practice.locator('[data-question="xtx"]');
  await fillMatrix(xtx, [["5", "22", "14"], ["22", "88", "51"], ["14", "51", "38"]]);
  await xtx.getByTestId("validate").click();
  await expect(xtx.locator("[data-verdict=incorrect]")).toContainText("le nombre d'observations");
  await fillMatrix(xtx, [["6"]]);
  await xtx.getByTestId("validate").click();
  await expect(xtx.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const coefficients = practice.locator('[data-question="coefficients"]');
  for (const [i, value] of ["2", "4", "17"].entries()) await coefficients.getByRole("textbox").nth(i).fill(value);
  await coefficients.getByTestId("validate").click();
  await expect(coefficients.locator("[data-verdict=incorrect]")).toContainText("la constante");
  for (const [i, value] of ["17", "4", "2"].entries()) await coefficients.getByRole("textbox").nth(i).fill(value);
  await coefficients.getByTestId("validate").click();
  await expect(coefficients.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const fit = practice.locator('[data-question="fit"]');
  for (const [i, value] of ["16", "0,90"].entries()) await fit.getByRole("textbox").nth(i).fill(value);
  await fit.getByTestId("validate").click();
  await expect(fit.locator('[data-verdict="valid-alternative"]')).toContainText("n'arrondissez qu'à la fin");
  await practice.getByRole("button", { name: "Suivant" }).click();

  const prediction = practice.locator('[data-question="prediction"]');
  await prediction.getByRole("textbox").fill("abc");
  await prediction.getByTestId("validate").click();
  await expect(prediction).toContainText("Cette valeur n'est pas un nombre");
  await prediction.getByRole("textbox").fill("37");
  await prediction.getByTestId("validate").click();
  await expect(prediction.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("an invalid input is explained and its cell is marked", async ({ page }) => {
  const table = page.getByRole("table", { name: "Données" });
  const rows = [["1", "2", "3"], ["2", "", "5"], ["3", "1", "4"]];
  for (const [r, row] of rows.entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("Une case de cette ligne est vide");
  await expect(table.getByLabel("Ligne 2, colonne 2", { exact: true })).toHaveAttribute("aria-invalid", "true");
  await table.getByLabel("Ligne 2, colonne 2", { exact: true }).fill("4");
  await table.getByLabel("Ligne 3, colonne 1", { exact: true }).fill("");
  await table.getByLabel("Ligne 3, colonne 2", { exact: true }).fill("");
  await table.getByLabel("Ligne 3, colonne 3", { exact: true }).fill("");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("Il faut au moins 3 observations");
});

test("a new exercise, and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Équations normales");
  await page.keyboard.press("Escape");
});

test("an expansion with three-digit entries wraps or scrolls inside the explanation", async ({ page }) => {
  await example(page, "Deux variables, coefficients entiers");
  const table = page.getByRole("table", { name: "Données" });
  const data = [[512, 230, 640], [430, 310, 720], [388, 415, 650], [601, 255, 810], [475, 380, 790], [540, 290, 760]];
  for (const [r, row] of data.entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(String(value));
  await page.keyboard.press("Control+Enter");
  const determinant = explanation(page).locator('[data-kind="inv.determinant"]');
  await expect(determinant).toContainText("92990677275");
  await determinant.scrollIntoViewIfNeeded();
  // Neither the explanation nor the page is pushed wider than its box, and a long line breaks instead of being cut.
  const widths = await page.evaluate(() => {
    const box = document.querySelector<HTMLElement>('[data-testid="explanation"]')!;
    const page = document.documentElement;
    return { explanation: box.scrollWidth - box.clientWidth, page: page.scrollWidth - page.clientWidth };
  });
  expect(widths.explanation).toBeLessThanOrEqual(1);
  expect(widths.page).toBeLessThanOrEqual(1);
  const lines = determinant.locator("[class*=wrapped]");
  await expect(lines.first()).toBeVisible();
  const clipped = await lines.evaluateAll((elements) => elements.filter((e) => e.scrollWidth > e.clientWidth + 1).length);
  expect(clipped).toBe(0);
});

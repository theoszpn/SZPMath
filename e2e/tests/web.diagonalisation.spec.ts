// The diagonalisation page: built on the shared skeleton, with the shared determinant method and the Gauss elimination.
import { expect, test, type Locator, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");
const spaces = (page: Page) => explanation(page).locator('section[data-kind="diag.eigenspace"]');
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
  await page.goto(`${ORIGIN}/#/m/algebre/diagonalisation`);
  await engineReady(page);
});

test("a typed matrix is diagonalised from the keyboard", async ({ page }) => {
  const matrix = page.getByRole("group", { name: "Matrice à diagonaliser" });
  await expect(matrix.getByRole("textbox")).toHaveCount(9);
  const entries = ["2", "1", "", "", "3", "", "1", "-1", "4"];
  for (const [i, value] of entries.entries()) await matrix.getByRole("textbox").nth(i).fill(value);
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toContainText("valeurs propres distinctes, rangées par ordre croissant");
  await expect(spaces(page)).toHaveCount(3);
  await expect(explanation(page)).toContainText("est diagonalisable");
});

test("an example ends with D and P, and the eigenspace steps hold the folded Gauss elimination", async ({ page }) => {
  await example(page, "Valeur propre double, diagonalisable");
  await expect(spaces(page)).toHaveCount(2);
  await expect(explanation(page)).toContainText("la dimension est égale à la multiplicité");
  await expect(explanation(page).locator('section[data-kind="diag.dp"]')).toHaveCount(1);
  await expect(explanation(page).locator('section[data-kind="diag.verify"]')).toHaveCount(1);
  await expect(explanation(page).locator('section[data-kind="diag.powers"]')).toHaveCount(1);
  // The Gauss steps of the first eigenspace are folded; opening one shows the elimination.
  const elimination = spaces(page).first().locator('details[data-kind="gauss.elimination"]').first();
  await expect(elimination).toBeAttached();
  await expect(elimination).not.toHaveAttribute("open", "");
  await elimination.locator("summary").click();
  await expect(elimination).toHaveAttribute("open", "");
  await expect(elimination).toContainText("pivot");
  // The eigenspace of the double eigenvalue has two free unknowns, so two eigenvectors.
  await expect(spaces(page).first()).toContainText("dimension");
});

test("every kind of matrix reaches its conclusion", async ({ page }) => {
  await example(page, "Deux valeurs propres");
  await expect(spaces(page)).toHaveCount(2);
  await expect(explanation(page)).toContainText("On pouvait le prévoir");
  await example(page, "Trois valeurs propres");
  await expect(spaces(page)).toHaveCount(3);
  await example(page, "Matrice symétrique, valeurs irrationnelles");
  await expect(spaces(page)).toHaveCount(2);
  await expect(explanation(page)).toContainText("symétrique");
});

test("a matrix with a too small eigenspace is explained, not refused", async ({ page }) => {
  await example(page, "Non diagonalisable");
  await expect(explanation(page)).toContainText("n'est pas diagonalisable");
  await expect(explanation(page)).toContainText("il manque des vecteurs propres");
  await expect(spaces(page)).toHaveCount(2);
  await expect(explanation(page).locator('section[data-kind="diag.dp"]')).toHaveCount(0);
});

test("a matrix with no real eigenvalue is explained, not refused", async ({ page }) => {
  await example(page, "Aucune valeur propre réelle");
  await expect(explanation(page)).toContainText("n'a aucune racine réelle");
  await expect(explanation(page)).toContainText("n'est pas diagonalisable dans");
  await expect(spaces(page)).toHaveCount(0);
});

test("a letter in the matrix is refused with a clear message", async ({ page }) => {
  const matrix = page.getByRole("group", { name: "Matrice à diagonaliser" });
  await cell(matrix, 1, 1).fill("m");
  await cell(matrix, 2, 2).fill("1");
  await cell(matrix, 3, 3).fill("1");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("nombres rationnels").first()).toBeVisible();
  await expect(spaces(page)).toHaveCount(0);
});

test("the inspector explains an eigenvalue", async ({ page }) => {
  await example(page, "Deux valeurs propres");
  const step = explanation(page).locator('section[data-kind="diag.eigenvalues"]');
  await step.locator("[data-v]").last().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("practice: the polynomial, the eigenvalues, an eigenvector, the diagnosis, then P", async ({ page }) => {
  await example(page, "Deux valeurs propres"); // A = [[4, 1], [2, 3]]: (l - 2)(l - 5), vectors (-1/2, 1) and (1, 1)
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const next = practice.getByRole("button", { name: "Suivant" });

  const polynomial = practice.locator('[data-question="polynomial"]');
  await polynomial.getByRole("textbox").fill("l^2 - 7l + 12");
  await polynomial.getByTestId("validate").click();
  await expect(polynomial.locator("[data-verdict=incorrect]")).toContainText("Ce n'est pas le polynôme caractéristique");
  await polynomial.getByRole("textbox").fill("(l-2)(l-5)");
  await polynomial.getByTestId("validate").click();
  await expect(polynomial.locator("[data-verdict=correct]")).toBeVisible();
  await next.click();

  const eigenvalues = practice.locator('[data-question="eigenvalues"]');
  await eigenvalues.getByRole("textbox").nth(0).fill("-2");
  await eigenvalues.getByRole("textbox").nth(1).fill("5");
  await eigenvalues.getByTestId("validate").click();
  await expect(eigenvalues.locator("[data-verdict=incorrect]")).toContainText("les opposées");
  await eigenvalues.getByRole("textbox").nth(0).fill("5");
  await eigenvalues.getByRole("textbox").nth(1).fill("2");
  await eigenvalues.getByTestId("validate").click();
  await expect(eigenvalues.locator("[data-verdict=valid-alternative]")).toContainText("n'importe quel ordre");
  await next.click();

  const vector = practice.locator('[data-question="eigenvector"]');
  await fillMatrix(vector, [["1"], ["2"]]);
  await vector.getByTestId("validate").click();
  await expect(vector.locator("[data-verdict=incorrect]")).toContainText("n'est pas un vecteur propre");
  await fillMatrix(vector, [["3"], ["3"]]);
  await vector.getByTestId("validate").click();
  await expect(vector.locator("[data-verdict=valid-alternative]")).toBeVisible();
  await next.click();

  const diagonalisable = practice.locator('[data-question="diagonalisable"]');
  await diagonalisable.locator('[data-option="no"]').click();
  await diagonalisable.getByTestId("validate").click();
  await expect(diagonalisable.locator("[data-verdict=incorrect]")).toContainText("est diagonalisable");
  await diagonalisable.locator('[data-option="yes"]').click();
  await diagonalisable.getByTestId("validate").click();
  await expect(diagonalisable.locator("[data-verdict=correct]")).toBeVisible();
  await next.click();

  // D = diag(2, 5): the columns of P must be in the same order.
  const p = practice.locator('[data-question="p"]');
  await fillMatrix(p, [["1", "-1"], ["1", "2"]]);
  await p.getByTestId("validate").click();
  await expect(p.locator("[data-verdict=incorrect]")).toContainText("pas dans l'ordre de");
  await fillMatrix(p, [["-1", "1"], ["2", "1"]]);
  await p.getByTestId("validate").click();
  await expect(p.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Polynôme caractéristique");
});

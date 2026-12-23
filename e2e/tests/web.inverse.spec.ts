// The Inverse page: three methods on the shared skeleton, with the shared determinant method for the comatrix.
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
  await page.goto(`${ORIGIN}/#/m/algebre/inverse`);
  await engineReady(page);
});

test("the cofactor method: determinant, folded cofactors, transposition, inverse and check", async ({ page }) => {
  await example(page, "Ordre 3, avec des fractions");
  await expect(explanation(page)).toContainText("Il n'est pas nul");
  const cofactors = explanation(page).locator('[data-kind="inverse.cofactor"]');
  await expect(cofactors).toHaveCount(9);
  await expect(cofactors.first()).not.toHaveAttribute("open", "");
  await cofactors.first().locator("summary").click();
  await expect(cofactors.first()).toHaveAttribute("open", "");
  await expect(cofactors.first()).toContainText("Le cofacteur est le mineur multiplié par");
  await expect(explanation(page)).toContainText("Oublier cette transposition");
  await expect(explanation(page).getByRole("heading", { name: "Vérification", exact: true })).toBeVisible();
  await expect(explanation(page)).toContainText("est inversible et son inverse est");
  await expect(explanation(page)).toContainText("résolvant le système");
});

test("a singular matrix is explained, not refused", async ({ page }) => {
  await example(page, "Matrice non inversible");
  await expect(explanation(page)).toContainText("il est nul");
  await expect(explanation(page)).toContainText("n'est pas inversible");
  await expect(explanation(page).locator('[data-kind="inverse.cofactor"]')).toHaveCount(0);
  await expect(explanation(page).getByRole("heading", { name: "Vérification" })).toHaveCount(0);
});

test("the system method reads the inverse from the coefficients of the second member", async ({ page }) => {
  await example(page, "Par un système");
  await expect(explanation(page)).toContainText("seconds membres littéraux");
  await expect(explanation(page).getByRole("heading", { name: "Lecture de l'inverse" })).toBeVisible();
  await expect(explanation(page)).toContainText("est inversible et son inverse est");
});

test("Gauss-Jordan is labelled outside the course", async ({ page }) => {
  await example(page, "Par Gauss-Jordan");
  await expect(page.getByText("Hors programme").first()).toBeVisible();
  await expect(explanation(page)).toContainText("n'est pas au programme du cours");
  await expect(explanation(page).locator('[data-kind="inverse.gj_column"]')).toHaveCount(3);
  await expect(explanation(page)).toContainText("est inversible et son inverse est");
});

test("practice: a typical mistake, then the right answer, on each question", async ({ page }) => {
  await example(page, "Ordre 2");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const next = practice.getByRole("button", { name: "Suivant" });

  const determinant = practice.locator('[data-question="determinant"]');
  await determinant.getByRole("textbox").fill("-1");
  await determinant.getByTestId("validate").click();
  await expect(determinant.locator("[data-verdict=incorrect]")).toContainText("le signe est faux");
  await determinant.getByRole("textbox").fill("1");
  await determinant.getByTestId("validate").click();
  await expect(determinant.locator("[data-verdict=correct]")).toBeVisible();
  await next.click();

  const invertible = practice.locator('[data-question="invertible"]');
  await invertible.locator('[data-option="no"]').click();
  await invertible.getByTestId("validate").click();
  await expect(invertible.locator("[data-verdict=incorrect]")).toContainText("une matrice carrée est inversible");
  await invertible.locator('[data-option="yes"]').click();
  await invertible.getByTestId("validate").click();
  await expect(invertible.locator("[data-verdict=correct]")).toBeVisible();
  await next.click();

  // A = [[3, 5], [1, 2]]: com(A) = [[2, -1], [-5, 3]]; the transposed one is the typical slip.
  const comatrix = practice.locator('[data-question="comatrix"]');
  await fillMatrix(comatrix, [["2", "-5"], ["-1", "3"]]);
  await comatrix.getByTestId("validate").click();
  await expect(comatrix.locator("[data-verdict=incorrect]")).toContainText("transposée de la comatrice");
  await fillMatrix(comatrix, [["2", "-1"], ["-5", "3"]]);
  await comatrix.getByTestId("validate").click();
  await expect(comatrix.locator("[data-verdict=correct]")).toBeVisible();
  await next.click();

  const inverse = practice.locator('[data-question="inverse"]');
  await fillMatrix(inverse, [["2", "-1"], ["-5", "3"]]);
  await inverse.getByTestId("validate").click();
  await expect(inverse.locator("[data-verdict=incorrect]")).toContainText("il manque la transposition");
  await fillMatrix(inverse, [["2", "-5"], ["-1", "3"]]);
  await inverse.getByTestId("validate").click();
  await expect(inverse.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Méthode des cofacteurs");
});

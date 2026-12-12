// The Inférence sur la régression page (bonus): tests of the coefficients and of the model.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible({ timeout: 30_000 });
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/modeles-apprentissage/inference-regression`);
  await engineReady(page);
});

test("the tests of a model, with one and two variables", async ({ page }) => {
  await example(page, "Deux variables");
  for (const title of ["Estimer par les moindres carrés", "Calculer les résidus", "Estimer la variance des erreurs", "Calculer les erreurs standards",
    "Tester chaque coefficient", "Tester le modèle dans son ensemble", "Vérifier la normalité des résidus"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="ir.fisher"]')).toContainText("On rejette");
  await example(page, "Une variable");
  await expect(explanation(page).locator('[data-kind="ir.correlation"]')).toContainText("les deux tests n'en font qu'un");
  await example(page, "Une liaison non significative");
  await expect(explanation(page).locator('[data-kind="ir.fisher"]')).toContainText("On ne rejette pas");
  await example(page, "Deux variables très liées");
  await expect(explanation(page).locator('[data-kind="ir.normality"]')).toBeVisible();
});

test("the inspector opens on a standard error and on a key word", async ({ page }) => {
  await example(page, "Deux variables");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="ir.errors"] table tbody tr').first().locator("[data-v]").nth(2).click();
  await expect(inspector.getByTestId("value-view")).toContainText("Erreur standard");
  await explanation(page).locator('[data-concept="test-de-student"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("significativement");
});

test("practice: a wrong variance is explained", async ({ page }) => {
  await example(page, "Une variable");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const question = page.getByTestId("practice").locator('[data-question="sigma"]');
  await question.getByRole("textbox").fill("1000");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=incorrect]")).toContainText("SSE");
});

test("too few observations are explained, and a new exercise can be drawn", async ({ page }) => {
  const table = page.getByRole("table", { name: "Données" });
  for (const [r, row] of [["1", "3"], ["2", "5"]].entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("Il faut au moins 3 observations");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Test de Fisher");
});

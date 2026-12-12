// The Régression simple page: the line, the curves reached by a change of variable, practice.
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
  await page.goto(`${ORIGIN}/#/m/modeles-apprentissage/regression-simple`);
  await engineReady(page);
});

test("a line, then the three curves", async ({ page }) => {
  await example(page, "Une droite");
  for (const title of ["Dresser le tableau de calcul", "Calculer variances, covariance et corrélation", "Calculer la droite des moindres carrés",
    "Valeurs prédites et résidus", "Mesurer la qualité du modèle", "Calculer une prévision"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="rs.line"] svg').first()).toBeVisible();
  await example(page, "Une liaison décroissante");
  await expect(explanation(page).locator('[data-kind="rs.statistics"]')).toContainText("tend à diminuer");
  await expect(explanation(page).locator('[data-kind="rs.prediction"]')).toContainText("extrapolation");
  await example(page, "Un modèle exponentiel");
  await expect(explanation(page).locator('[data-kind="rs.back"]')).toContainText("sous la forme");
  await example(page, "Un modèle puissance");
  await expect(explanation(page).locator('[data-kind="rs.quality"]')).toContainText("n'est pas garantie");
  await example(page, "Un modèle logarithmique");
  await expect(explanation(page).locator('[data-kind="rs.back"]')).toContainText("directement le modèle");
});

test("the inspector opens on a deviation and on a key word", async ({ page }) => {
  await example(page, "Une droite");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="rs.table"] table tbody tr').first().locator("[data-v]").nth(2).click();
  await expect(inspector.getByTestId("value-view")).toContainText("Écart à la moyenne");
  await explanation(page).locator('[data-concept="droite-de-regression"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("point moyen");
});

test("practice: a wrong covariance is explained", async ({ page }) => {
  await example(page, "Une droite");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const cov = practice.locator('[data-question="cov"]');
  await cov.getByRole("textbox").fill("1");
  await cov.getByTestId("validate").click();
  await expect(cov.locator("[data-verdict=incorrect]")).toContainText("produits des écarts");
});

test("an invalid value is explained, and a new exercise can be drawn", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Modèle cherché" }).getByText("Une courbe").click();
  const table = page.getByRole("table", { name: "Données" });
  for (const [r, row] of [["1", "2"], ["2", "-3"], ["3", "5"]].entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("strictement positif");
  await expect(table.getByLabel("Ligne 2, colonne 2", { exact: true })).toHaveAttribute("aria-invalid", "true");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Droite de régression");
});

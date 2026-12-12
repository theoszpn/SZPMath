// The Qualité et comparaison de modèles page: residuals, sums of squares and the model to keep.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/modeles-apprentissage/qualite-modeles`);
  await engineReady(page);
});

test("examples compare the models and predict", async ({ page }) => {
  await example(page, "Deux modèles à comparer");
  await expect(explanation(page).locator('[data-kind="qm.fitted"]')).toHaveCount(2);
  await expect(explanation(page).locator('[data-kind="qm.comparison"]')).toContainText("On retient le modèle");
  await expect(explanation(page).locator('[data-kind="qm.prediction"]')).toBeVisible();
  await example(page, "Une ou deux variables");
  await expect(explanation(page).locator('[data-kind="qm.comparison"]')).toContainText("ajouter une variable");
  await example(page, "Un modèle donné par sa SSE");
  await expect(explanation(page).locator('[data-kind="qm.r2"]').nth(1)).toContainText("comme dans une sortie de logiciel");
  await example(page, "Un seul modèle");
  await expect(explanation(page).locator('[data-kind="qm.comparison"]')).toHaveCount(0);
  await expect(explanation(page).locator('[data-kind="qm.prediction"]')).toContainText("extrapolation");
});

test("the inspector opens on a residual and on a key word", async ({ page }) => {
  await example(page, "Un seul modèle");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="qm.fitted"] table tbody tr').first().locator("[data-v]").nth(2).click();
  await expect(inspector.getByTestId("value-view")).toContainText("Résidu");
  await explanation(page).locator('[data-concept="equations-normales"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("les sommes des");
});

test("practice: a wrong then right SSE after the residuals", async ({ page }) => {
  await example(page, "Un seul modèle");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const residuals = practice.locator('[data-question="residuals"]');
  // y = 3 + 2x on (2,7) (3,10) (5,13) (6,16) (8,19)
  for (const [i, value] of ["0", "1", "0", "1", "0"].entries()) await residuals.getByRole("textbox").nth(i).fill(value);
  await residuals.getByTestId("validate").click();
  await expect(residuals.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();
  const sse = practice.locator('[data-question="sse"]');
  await sse.getByRole("textbox").fill("4");
  await sse.getByTestId("validate").click();
  await expect(sse.locator("[data-verdict=incorrect]")).toContainText("au carré");
  await sse.getByRole("textbox").fill("2");
  await sse.getByTestId("validate").click();
  await expect(sse.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid SSE is explained, and a new exercise can be drawn", async ({ page }) => {
  const table = page.getByRole("table", { name: "Données" });
  for (const [r, row] of [["1", "3"], ["2", "5"]].entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByLabel("Coefficient bêta 0 du modèle M1").fill("1");
  await page.getByLabel("Coefficient bêta 1 du modèle M1").fill("2");
  await page.getByRole("radiogroup", { name: "Second modèle" }).getByText("SSE seule").click();
  await page.getByLabel("Somme des carrés résiduelle de M2").fill("-1");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("positive ou nulle");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Équation normale");
});

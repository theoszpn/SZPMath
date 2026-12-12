// The Matrice de confusion page: counts or a list, the matrix, the metrics and their reading.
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
  await page.goto(`${ORIGIN}/#/m/modeles-apprentissage/matrice-confusion`);
  await engineReady(page);
});

test("examples go from the data to the reading of the errors", async ({ page }) => {
  await example(page, "Probabilités et seuil");
  for (const title of ["Repérer le cas de chaque observation", "Construire la matrice de confusion", "Calculer les métriques", "Vérifier les calculs",
    "Comparer au modèle naïf", "Lire les erreurs"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="mc.classify"]')).toContainText("la probabilité vaut exactement le seuil");
  await example(page, "Une classe rare");
  await expect(explanation(page).locator('[data-kind="mc.baseline"]')).toContainText("très déséquilibrées");
  await example(page, "Un modèle qui ne prédit jamais 1");
  await expect(explanation(page).locator('[data-kind="mc.metrics"]')).toContainText("non défini");
});

test("the inspector opens on a metric and on a key word", async ({ page }) => {
  await example(page, "Quatre effectifs");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="mc.metrics"] table tbody tr').first().locator("[data-v]").last().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Métrique");
  await explanation(page).locator('[data-concept="modele-naif"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("la classe la plus fréquente");
});

test("practice: a wrong then a right accuracy", async ({ page }) => {
  await example(page, "Quatre effectifs");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const question = page.getByTestId("practice").locator('[data-question="accuracy"]');
  await question.getByRole("textbox").fill("86");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=incorrect]")).toContainText("pourcentage");
  await question.getByRole("textbox").fill("0,86");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid count is explained, and a new exercise can be drawn", async ({ page }) => {
  for (const [label, value] of [["Vrais négatifs", "5"], ["Faux positifs", "-1"], ["Faux négatifs", "2"], ["Vrais positifs", "3"]]) await page.getByLabel(label!).fill(value!);
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("Un effectif est un entier");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("fausses omissions");
});

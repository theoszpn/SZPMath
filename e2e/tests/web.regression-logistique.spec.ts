// The Régression logistique page: scores, classes, confusion matrix, log-loss and boundary.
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
  await page.goto(`${ORIGIN}/#/m/modeles-apprentissage/regression-logistique`);
  await engineReady(page);
});

test("an example is evaluated from the model to the boundary", async ({ page }) => {
  await example(page, "Une variable, seuil 0,5");
  for (const title of ["Écrire le modèle", "Calculer les scores, les probabilités et les classes", "Construire la matrice de confusion", "Calculer la log-loss",
    "Déterminer la frontière de décision", "Classer la nouvelle observation"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="rl.scores"]')).toContainText("la probabilité vaut exactement le seuil");
  await expect(explanation(page).locator('[data-kind="rl.confusion"]')).toContainText("VN");
  await expect(explanation(page).locator('[data-kind="rl.logloss"]')).toContainText("le modèle fait mieux");
  await expect(explanation(page).locator('[data-kind="rl.boundary"]')).toContainText("La frontière est une valeur seuil");
  await example(page, "Deux variables");
  await expect(explanation(page).locator('[data-kind="rl.boundary"]')).toContainText("la frontière est une droite");
  await example(page, "Un seuil abaissé à 0,3");
  await expect(explanation(page).locator('[data-kind="rl.boundary"]')).toContainText("en inversant la sigmoïde");
  await example(page, "Trois variables");
  await expect(explanation(page).locator('[data-kind="rl.boundary"]')).toContainText("celle d'un plan");
});

test("the inspector opens on a probability and on a key word", async ({ page }) => {
  await example(page, "Une variable, seuil 0,5");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="rl.scores"] table tbody tr').first().locator("[data-v]").nth(3).click();
  await expect(inspector.getByTestId("value-view")).toContainText("Probabilité prédite");
  await explanation(page).locator('[data-concept="log-loss"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("entropie croisée");
});

test("practice: a score, then a wrong and a right set of classes", async ({ page }) => {
  await example(page, "Une variable, seuil 0,5");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const score = practice.locator('[data-question="score"]');
  await score.getByRole("textbox").nth(0).fill("-4,5");
  await score.getByRole("textbox").nth(1).fill("0,99");
  await score.getByTestId("validate").click();
  await expect(score.locator("[data-verdict=incorrect]")).toContainText("Pour la probabilité");
  await score.getByRole("textbox").nth(1).fill("0,01");
  await score.getByTestId("validate").click();
  await expect(score.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const classes = practice.locator('[data-question="classes"]');
  await classes.locator('[data-option="4"]').click();
  await classes.getByTestId("validate").click();
  await expect(classes.locator("[data-verdict=incorrect]")).toContainText("Il manque au moins une observation");
  for (const i of ["3", "5"]) await classes.locator(`[data-option="${i}"]`).click();
  await classes.getByTestId("validate").click();
  await expect(classes.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid class is explained and its cell is marked", async ({ page }) => {
  await page.getByLabel("Coefficient bêta 0").fill("-3");
  await page.getByLabel("Coefficient bêta 1").fill("1");
  const table = page.getByRole("table", { name: "Données" });
  for (const [r, row] of [["1", "0"], ["4", "2"]].entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("La classe réelle vaut 0 ou 1");
  await expect(table.getByLabel("Ligne 2, colonne 2", { exact: true })).toHaveAttribute("aria-invalid", "true");
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Rapport de cotes");
});

test("a pasted table longer than the limit says so, and a refusal on a long form is brought into view", async ({ page }) => {
  const rows = Array.from({ length: 24 }, (_, i) => `${i + 1}\t${i % 2}`).join("\n");
  await page.getByTestId("solve").scrollIntoViewIfNeeded();
  await page.getByRole("table", { name: "Données" }).getByLabel("Ligne 1, colonne 1", { exact: true }).focus();
  await page.evaluate((text) => {
    const data = new DataTransfer();
    data.setData("text", text);
    document.activeElement!.dispatchEvent(new ClipboardEvent("paste", { clipboardData: data, bubbles: true, cancelable: true }));
  }, rows);
  await expect(page.getByRole("table", { name: "Données" }).locator("tbody tr")).toHaveCount(20);
  await expect(page.getByRole("status")).toContainText("Nombre maximal de lignes atteint (20)");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toBeInViewport();
});

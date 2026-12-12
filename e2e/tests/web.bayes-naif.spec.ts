// The Classification bayésienne naïve page (bonus): words and numbers, decision, practice.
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
  await page.goto(`${ORIGIN}/#/m/modeles-apprentissage/bayes-naif`);
  await engineReady(page);
});

test("words, numbers and a zero frequency", async ({ page }) => {
  await example(page, "Mots et nombres");
  for (const title of ["Calculer la proportion de chaque classe", "Calculer le produit de chaque classe", "Décider"]) {
    await expect(explanation(page).getByRole("heading", { name: title }).first()).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="bn.density"]')).toContainText("loi normale");
  await expect(explanation(page).locator('[data-kind="bn.decision"]')).toContainText("Accepté");
  await example(page, "Une variable numérique");
  await expect(explanation(page).locator('[data-kind="bn.decision"]')).toContainText("on prédit cette classe");
  await example(page, "Une fréquence nulle");
  await expect(explanation(page).locator('[data-kind="bn.frequency"]').first()).toContainText("Le cours n'applique aucune correction");
});

test("the inspector opens on a proportion and on a key word", async ({ page }) => {
  await example(page, "Deux variables en mots");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="bn.priors"] table tbody tr').first().locator("[data-v]").first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Proportion");
  await explanation(page).locator('[data-concept="probabilite-a-priori"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("avant de regarder");
});

test("practice: wrong then right proportions", async ({ page }) => {
  await example(page, "Deux variables en mots");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const question = page.getByTestId("practice").locator('[data-question="priors"]');
  await question.getByRole("textbox").nth(0).fill("0,3");
  await question.getByRole("textbox").nth(1).fill("0,7");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=incorrect]")).toContainText("effectif");
  await question.getByRole("textbox").nth(0).fill("0,5");
  await question.getByRole("textbox").nth(1).fill("0,5");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid word is explained, and a new exercise can be drawn", async ({ page }) => {
  const table = page.getByRole("table", { name: "Données" });
  for (const [r, row] of [["a", "A"], ["b_c", "A"], ["a", "B"], ["b", "B"]].entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByLabel("Valeur de la variable 1 à classer").fill("a");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("Écrivez un mot court");
  await expect(table.getByLabel("Ligne 2, colonne 1", { exact: true })).toHaveAttribute("aria-invalid", "true");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Probabilité a priori");
});

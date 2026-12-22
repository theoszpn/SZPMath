// The Deux échantillons page: four comparisons, the decision by critical value and by p-value, practice.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const explanation = (page: Page) => page.getByTestId("explanation");

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/stat-inferentielle/deux-echantillons`);
  await engineReady(page);
});

test("two means: the statistic, both decision rules, a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Deux lignes d'embouteillage");
  for (const heading of ["Ce que l'on compare", "Les hypothèses", "La statistique de test", "Décision par la valeur critique", "Décision par la p-valeur"]) {
    await expect(explanation(page)).toContainText(heading);
  }
  await expect(explanation(page)).toContainText("rien ne permet d'affirmer que la moyenne de la première population");
  await explanation(page).getByText("zone de rejet", { exact: true }).first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("Zone de rejet");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="ts.pvalue"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("small samples use Student with the pooled variance; paired data work on differences", async ({ page }) => {
  await example(page, "Deux petits groupes (Student)");
  await expect(explanation(page)).toContainText("loi de Student");
  await expect(explanation(page)).toContainText("variance commune");
  await example(page, "Avant et après une formation");
  await expect(explanation(page)).toContainText("ne sont pas indépendantes");
  await expect(explanation(page)).toContainText("unilatéral, à droite");
});

test("two proportions use the common proportion; two variances use Fisher", async ({ page }) => {
  await example(page, "Deux taux de réponse");
  await expect(explanation(page)).toContainText("proportion commune");
  await example(page, "Deux machines, deux dispersions");
  await expect(explanation(page)).toContainText("loi de Fisher");
  await expect(explanation(page)).toContainText("populations soient normales");
});

test("typed series are summarised first", async ({ page }) => {
  await example(page, "Deux lignes d'embouteillage");
  await page.getByRole("radiogroup", { name: "Données" }).getByText("Séries saisies").click();
  const cells = page.locator("[data-cell]");
  const values = ["10", "8", "12", "9", "11", "7", "14", "10"];
  for (let i = 0; i < values.length; i++) await cells.nth(i).fill(values[i]!);
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toContainText("Les valeurs résumées à partir des séries");
});

test("an unreadable risk is refused inline", async ({ page }) => {
  await example(page, "Deux lignes d'embouteillage");
  await page.getByRole("textbox", { name: "Seuil α" }).fill("0,7");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("au plus égal à 0,5").first()).toBeVisible();
});

test("practice: the variance instead of the standard error, then right", async ({ page }) => {
  await example(page, "Deux lignes d'embouteillage");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const se = page.getByTestId("practice").locator('[data-question="se"]');
  await se.getByRole("textbox").fill("1,2533");
  await se.getByTestId("validate").click();
  await expect(se.locator("[data-verdict=incorrect]")).toContainText("la variance");
  await se.getByRole("textbox").fill("1,12");
  await se.getByTestId("validate").click();
  await expect(se.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Deux proportions");
});

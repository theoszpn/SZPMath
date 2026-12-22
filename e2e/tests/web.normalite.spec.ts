// The Normalité page: Jarque-Bera on a series, the decision, practice and an invalid risk.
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
  await page.goto(`${ORIGIN}/#/m/stat-inferentielle/normalite`);
  await engineReady(page);
});

test("a skewed series is rejected; a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Des délais très étalés");
  for (const heading of ["Ce que l'on teste", "Calculer l'asymétrie et l'aplatissement", "Calculer la statistique de Jarque-Bera", "Décision par la p-valeur"]) {
    await expect(explanation(page)).toContainText(heading);
  }
  await expect(explanation(page)).toContainText("on peut affirmer que la population n'est pas normale");
  await explanation(page).getByText("test de normalité", { exact: true }).first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("Test de normalité");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="ts.pvalue"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("a bell-shaped series keeps H0 without proving it", async ({ page }) => {
  await example(page, "Des mesures en cloche");
  await expect(explanation(page)).toContainText("on ne rejette pas");
  await expect(explanation(page)).toContainText("rien ne permet d'affirmer");
});

test("an unreadable risk is refused inline", async ({ page }) => {
  await example(page, "Des mesures en cloche");
  await page.getByRole("textbox", { name: "Seuil α" }).fill("0,7");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("au plus égal à 0,5").first()).toBeVisible();
});

test("practice: the skewness with the wrong sign, then right", async ({ page }) => {
  await example(page, "Des délais très étalés");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const skew = page.getByTestId("practice").locator('[data-question="skewness"]');
  await skew.getByRole("textbox").fill("-2,51");
  await skew.getByTestId("validate").click();
  await expect(skew.locator("[data-verdict=incorrect]")).toContainText("Le signe compte");
  await skew.getByRole("textbox").fill("2,51");
  await skew.getByTestId("validate").click();
  await expect(skew.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Test de Jarque-Bera");
});

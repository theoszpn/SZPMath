// The Khi-deux d'adéquation page: expected counts, merging, distance, decision, practice and an invalid input.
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
  await page.goto(`${ORIGIN}/#/m/stat-inferentielle/khi2-adequation`);
  await engineReady(page);
});

test("a die: the whole déroulement, a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Un dé équilibré ?");
  for (const heading of ["Ce que l'on teste", "Calculer les effectifs théoriques", "Calculer la distance du khi-deux", "Déterminer les degrés de liberté", "Décision par la p-valeur"]) {
    await expect(explanation(page)).toContainText(heading);
  }
  await expect(explanation(page)).toContainText("rien ne permet d'affirmer que la répartition n'est pas uniforme");
  await explanation(page).getByText("effectif théorique", { exact: true }).first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("Effectif théorique");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="ts.pvalue"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("small expected counts are merged and the count of classes drops", async ({ page }) => {
  await example(page, "Des pannes par semaine");
  await expect(explanation(page)).toContainText("on regroupe");
  await expect(explanation(page)).toContainText("Après regroupement");
  await example(page, "Des couleurs de bonbons");
  await expect(explanation(page)).toContainText("on peut affirmer que la répartition ne suit pas les proportions annoncées");
});

test("proportions that do not sum to 1 are refused inline", async ({ page }) => {
  await example(page, "Des couleurs de bonbons");
  await page.getByRole("table").first().getByRole("textbox").nth(2).fill("0,9");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("pour somme exactement 1").first()).toBeVisible();
});

test("practice: the degrees of freedom answered with k, then right", async ({ page }) => {
  await example(page, "Un dé équilibré ?");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const df = page.getByTestId("practice").locator('[data-question="df"]');
  await df.getByRole("textbox").fill("6");
  await df.getByTestId("validate").click();
  await expect(df.locator("[data-verdict=incorrect]")).toContainText("on retire 1");
  await df.getByRole("textbox").fill("5");
  await df.getByTestId("validate").click();
  await expect(df.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Effectifs et distance");
});

// The Dispersion page: the forms of data, the inspector, practice, a refused field.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const explanation = (page: Page) => page.getByTestId("explanation");

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible({ timeout: 30_000 });
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/stat-descriptive/dispersion`);
  await engineReady(page);
});

test("a raw series with an outlier, then classes", async ({ page }) => {
  await example(page, "Des temps de trajet");
  for (const title of ["Déterminer les quartiles", "Calculer la variance", "Calculer l'écart-type", "Tracer la boîte à moustaches"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-chart="box"]')).toBeVisible();
  await expect(explanation(page).locator('[data-kind="dp.box"]')).toContainText("Valeurs aberrantes");
  await example(page, "Des durées en classes");
  await expect(explanation(page).locator('[data-kind="dp.winsor"]')).toContainText("ne se calcule pas sur des classes");
});

test("the inspector opens on a value and on a key word", async ({ page }) => {
  await example(page, "Un tableau d'effectifs");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="dp.iqr"] [data-v]').last().click();
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await explanation(page).locator('[data-concept="ecart-interquartile"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("moitié centrale");
});

test("practice: a wrong variance is explained", async ({ page }) => {
  await example(page, "Un tableau d'effectifs");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const quartiles = practice.locator('[data-question="quartiles"]');
  for (const box of await quartiles.getByRole("textbox").all()) await box.fill("2");
  await quartiles.getByTestId("validate").click();
  await quartiles.getByRole("button", { name: "Voir la correction" }).click();
  await practice.getByRole("button", { name: "Suivant" }).click();
  const variance = practice.locator('[data-question="variance"]');
  await variance.getByRole("textbox").fill("123");
  await variance.getByTestId("validate").click();
  await expect(variance.locator("[data-verdict=incorrect]")).toContainText("carrés des écarts");
});

test("a refused percentage is named", async ({ page }) => {
  await example(page, "Des temps de trajet");
  await page.getByLabel("Pourcentage remplacé à chaque bout").fill("60");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("La part remplacée");
});

test("the box plot labels its outlier", async ({ page }) => {
  await example(page, "Des temps de trajet");
  const ticks = await explanation(page).locator('[data-chart="box"] text').allTextContents();
  expect(ticks).toContain("58");
});

// The Corrélation et régression page: examples, the inspector, practice, a refused cell.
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
  await page.goto(`${ORIGIN}/#/m/stat-descriptive/correlation-regression`);
  await engineReady(page);
});

test("the line, the test and the best model", async ({ page }) => {
  await example(page, "Révisions et note");
  for (const title of ["Tracer le nuage de points", "Calculer la covariance", "Calculer la droite de régression"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-chart="scatter"]')).toHaveCount(2);
  await expect(explanation(page).locator('[data-kind="cr.test"]')).toContainText("on rejette");
  await example(page, "Une croissance en courbe");
  await expect(explanation(page).locator('[data-kind="cr.models"]')).toContainText("Puissance");
});

test("the inspector opens on a value and on a key word", async ({ page }) => {
  await example(page, "Révisions et note");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="cr.covariance"] [data-v]').last().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Covariance");
  await explanation(page).locator('[data-concept="nuage-de-points"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("individu");
});

test("practice: a wrong covariance is explained", async ({ page }) => {
  await example(page, "Révisions et note");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const question = page.getByTestId("practice").locator('[data-question="cov"]');
  await question.getByRole("textbox").fill("1000");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=incorrect]")).toContainText("Koenig");
});

test("a bad cell is named", async ({ page }) => {
  const table = page.getByRole("table", { name: "Données appariées" });
  for (const [r, row] of [["1", "3"], ["2", "a"], ["3", "4"]].entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(table.getByLabel("Ligne 2, colonne 2", { exact: true })).toHaveAttribute("aria-invalid", "true");
});

test("each statistic shows its computation before its value, and the conclusion writes the line in decimals", async ({ page }) => {
  await example(page, "Révisions et note");
  const html = await explanation(page).innerHTML();
  for (const written of ["\\frac{34}{7}", "\\frac{80}{7}", "\\frac{169}{128}"]) expect(html).toContain(written);
  expect(html).toContain("\\approx 1{,}32");
  const loose = await explanation(page).evaluate((el) => (el as HTMLElement).innerText.match(/[^\s] [;:?!»%]/g));
  expect(loose).toBeNull();
});

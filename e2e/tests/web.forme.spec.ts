// The Forme page: a solved example, the inspector, practice with a wrong answer, a refused cell.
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
  await page.goto(`${ORIGIN}/#/m/stat-descriptive/forme`);
  await engineReady(page);
});

test("an example with its table, coefficients and chart", async ({ page }) => {
  await example(page, "Des temps d'attente");
  for (const title of ["Dresser le tableau de travail", "Mesurer l'asymétrie", "Mesurer l'aplatissement", "Comparer à la courbe normale"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="fo.skewness"]')).toContainText("queue à droite");
  await expect(explanation(page).locator('[data-chart="bars"]')).toBeVisible();
  await example(page, "Des durées en classes");
  await expect(explanation(page).locator('[data-chart="histogram"]')).toBeVisible();
});

test("the inspector opens on a value and on a key word", async ({ page }) => {
  await example(page, "Des temps d'attente");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="fo.skewness"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Coefficient de forme");
  await explanation(page).locator('[data-concept="asymetrie"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("s'étire");
});

test("practice: a wrong coefficient is explained", async ({ page }) => {
  await example(page, "Des temps d'attente");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const skew = page.getByTestId("practice").locator('[data-question="skewness"]');
  await skew.getByRole("textbox").fill("9");
  await skew.getByTestId("validate").click();
  await expect(skew.locator("[data-verdict=incorrect]")).toContainText("cube de l'écart-type");
});

test("a bad cell is named", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Forme des données" }).getByText("Valeurs et effectifs").click();
  const table = page.getByRole("table", { name: "Données" });
  for (const [r, row] of [["1", "3"], ["2", "0"]].entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("strictement positif");
});

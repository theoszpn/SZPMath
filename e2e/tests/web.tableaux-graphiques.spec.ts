// The Tableaux et graphiques page: the four forms of data, the inspector, practice, a refused cell.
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
  await page.goto(`${ORIGIN}/#/m/stat-descriptive/tableaux-graphiques`);
  await engineReady(page);
});

test("each type of variable has its charts", async ({ page }) => {
  await example(page, "Un caractère qualitatif");
  await expect(explanation(page).locator('[data-chart="pie"]')).toBeVisible();
  await expect(explanation(page).locator('[data-chart="bars"]')).toBeVisible();
  await example(page, "Des valeurs et leurs effectifs");
  await expect(explanation(page).locator('[data-chart="cumulative"]')).toBeVisible();
  await example(page, "Des durées en classes inégales");
  await expect(explanation(page).locator('[data-chart="histogram"]')).toBeVisible();
  await expect(explanation(page).getByRole("heading", { name: "Choisir le graphique" })).toBeVisible();
});

test("the inspector opens on a value and on a key word", async ({ page }) => {
  await example(page, "Une série brute");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="tg.table"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Fréquence");
  await explanation(page).locator('[data-concept="variable-quantitative-discrete"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("isolées");
});

test("practice: a proportion given for a percentage is explained", async ({ page }) => {
  await example(page, "Des durées en classes inégales");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const frequency = page.getByTestId("practice").locator('[data-question="frequency"]');
  await frequency.getByRole("textbox").fill("0,33");
  await frequency.getByTestId("validate").click();
  await expect(frequency.locator("[data-verdict=incorrect]")).toContainText("proportion");
});

test("a bad cell is named and the formula sheet opens", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Forme des données" }).getByText("Modalités").click();
  const table = page.getByRole("table", { name: "Données" });
  for (const [r, row] of [["rouge", "3"], ["rouge", "2"]].entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("figure déjà");
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Densité de fréquence");
});

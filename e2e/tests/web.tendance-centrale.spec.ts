// The Tendance centrale page: the three forms of data, the inspector, practice, a refused cell.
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
  await page.goto(`${ORIGIN}/#/m/stat-descriptive/tendance-centrale`);
  await engineReady(page);
});

test("the three forms of data", async ({ page }) => {
  await example(page, "Une série de notes");
  for (const title of ["Dresser le tableau", "Trouver le mode", "Déterminer la médiane", "Calculer la moyenne"]) {
    await expect(explanation(page).getByRole("heading", { name: title, exact: false }).first()).toBeVisible();
  }
  await expect(explanation(page).locator('[data-chart="bars"]')).toBeVisible();
  await example(page, "Des effectifs");
  await expect(explanation(page).locator('[data-kind="tc.trimmed"]')).toContainText("à chaque bout");
  await example(page, "Des classes inégales");
  await expect(explanation(page).locator('[data-chart="histogram"]')).toBeVisible();
  await expect(explanation(page).locator('[data-chart="cumulative"]')).toBeVisible();
  await expect(explanation(page).getByRole("heading", { name: "Trouver la classe modale" })).toBeVisible();
});

test("the inspector opens on a value and on a key word", async ({ page }) => {
  await example(page, "Une série de notes");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="tc.mean"] [data-v]').last().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Moyenne");
  await explanation(page).locator('[data-concept="mediane"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("moitiés");
});

test("practice: a mean given for the median is explained", async ({ page }) => {
  await example(page, "Une série de notes");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const mode = practice.locator('[data-question="mode"]');
  await mode.locator('[data-option="5"]').click();
  await mode.getByTestId("validate").click();
  await expect(mode.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();
  const median = practice.locator('[data-question="median"]');
  await median.getByRole("textbox").fill("11,64");
  await median.getByTestId("validate").click();
  await expect(median.locator("[data-verdict=incorrect]")).toContainText("C'est la moyenne");
});

test("a bad cell is named, the data follow to the next visit, and a new exercise can be drawn", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Forme des données" }).getByText("Valeurs et effectifs").click();
  const table = page.getByRole("table", { name: "Données" });
  for (const [r, row] of [["1", "3"], ["2", "0"]].entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("strictement positif");
  await expect(table.getByLabel("Ligne 2, colonne 2", { exact: true })).toHaveAttribute("aria-invalid", "true");
  await page.reload();
  await engineReady(page);
  await expect(page.getByRole("table", { name: "Données" }).getByLabel("Ligne 2, colonne 1", { exact: true })).toHaveValue("2");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Densité de fréquence");
});

test("the button says Calculer, French punctuation keeps its non-breaking space, a count axis has whole ticks, the mean shows its sum", async ({ page }) => {
  await expect(page.getByTestId("solve")).toHaveText("Calculer");
  await example(page, "Une série de notes");
  const loose = await explanation(page).evaluate((el) => (el as HTMLElement).innerText.match(/[^\s] [;:?!»%]/g));
  expect(loose).toBeNull();
  const bars = explanation(page).locator('[data-chart="bars"]').first();
  const ticks = await bars.locator("text").allTextContents();
  expect(ticks.filter((tick) => tick.includes(","))).toEqual([]);
  expect(await explanation(page).locator('[data-kind="tc.mean"]').innerHTML()).toContain("\\frac{128}{11}");
});

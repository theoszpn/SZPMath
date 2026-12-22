// The Arbres de décision page (bonus): separations from counts, a tree from data, practice.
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
  await page.goto(`${ORIGIN}/#/m/modeles-apprentissage/arbres-decision`);
  await engineReady(page);
});

test("separations and trees", async ({ page }) => {
  await example(page, "Une séparation");
  await expect(explanation(page).locator('[data-kind="ad.weighted"]')).toContainText("impureté pondérée");
  await example(page, "Deux séparations à comparer");
  await expect(explanation(page).locator('[data-kind="ad.comparison"]')).toContainText("est la meilleure");
  await example(page, "Un arbre à une variable");
  await expect(explanation(page).locator('[data-kind="ad.candidates"]').first()).toContainText("la règle de cette application");
  await expect(explanation(page).locator('[data-kind="ad.prediction"]')).toContainText("on prédit la classe");
  await example(page, "Un arbre à deux variables");
  await expect(explanation(page).locator('[data-kind="ad.tree"]')).toContainText("feuille");
});

test("the inspector opens on an impurity and on a key word", async ({ page }) => {
  await example(page, "Une séparation");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="ad.node"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Impureté");
  await explanation(page).locator('[data-concept="impurete-gini"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("nœud pur");
});

test("practice: a wrong then a right impurity", async ({ page }) => {
  await example(page, "Une séparation");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const question = page.getByTestId("practice").locator('[data-question="root"]');
  await question.getByRole("textbox").fill("1");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=incorrect]")).toContainText("entropie");
  await question.getByRole("textbox").fill("0,5");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=correct]")).toBeVisible();
});

test("wrong counts are explained, and a new exercise can be drawn", async ({ page }) => {
  for (const [label, value] of [["nœud", ["4", "4"]], ["fils gauche", ["3", "1"]], ["fils droit", ["2", "3"]]] as const) {
    for (const [k, count] of value.entries()) await page.getByLabel(`Effectif de la classe ${k + 1}, ${label}`, { exact: true }).fill(count);
  }
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("totaliser l'effectif du nœud");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Gain d'information");
});

test("French punctuation is typeset with non-breaking spaces", async ({ page }) => {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name: "Un arbre à deux variables", exact: true }).click();
  await expect(page.getByTestId("explanation")).toBeVisible();
  const text = await page.getByTestId("explanation").evaluate((element) => (element as HTMLElement).innerText);
  expect(text).toMatch(/[\u00a0\u202f][:;]/);
  expect(text).not.toMatch(/[a-zé] [:;?!]/);
});

// The Descente de gradient logistique page: iterations, warnings, final model and practice.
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
  await page.goto(`${ORIGIN}/#/m/modeles-apprentissage/descente-gradient-logistique`);
  await engineReady(page);
});

test("iterations, a too large step, a final model and separable data", async ({ page }) => {
  await example(page, "Deux itérations");
  await expect(explanation(page).locator('[data-kind="dg.iteration"]')).toHaveCount(2);
  await expect(explanation(page).locator('[data-kind="dg.cost"]')).toContainText("Tous les coefficients sont nuls");
  await expect(explanation(page).locator('[data-kind="dg.iteration"]').first()).toContainText("La log-loss a diminué");
  await expect(explanation(page).locator('[data-kind="dg.summary"] table tbody tr')).toHaveCount(3);
  await example(page, "Un pas trop grand");
  await expect(explanation(page).locator('[data-kind="dg.iteration"]')).toContainText("est trop grand");
  await example(page, "Avec un modèle final");
  await expect(explanation(page).locator('[data-kind="dg.final"]')).toContainText("Exactitude");
  await example(page, "Deux variables séparables");
  await expect(explanation(page).locator('[data-kind="dg.cost"]')).toContainText("parfaitement séparables");
});

test("the inspector opens on a derivative and on a key word", async ({ page }) => {
  await example(page, "Deux itérations");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="dg.iteration"]').first().locator("table tbody tr").last().locator("[data-v]").first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Dérivée partielle");
  await explanation(page).locator('[data-concept="descente-gradient"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("gradient");
});

test("practice: the start, then a gradient with the wrong sign", async ({ page }) => {
  await example(page, "Deux itérations");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const probability = practice.locator('[data-question="probability"]');
  await probability.getByRole("textbox").fill("0,5");
  await probability.getByTestId("validate").click();
  await expect(probability.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();
  const gradient = practice.locator('[data-question="gradient"]');
  await gradient.getByRole("textbox").nth(0).fill("0");
  await gradient.getByRole("textbox").nth(1).fill("0,58");
  await gradient.getByTestId("validate").click();
  await expect(gradient.locator("[data-verdict=incorrect]")).toContainText("signes sont inversés");
  await gradient.getByRole("textbox").nth(1).fill("-0,58");
  await gradient.getByTestId("validate").click();
  await expect(gradient.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid rate is explained, and a new exercise can be drawn", async ({ page }) => {
  const table = page.getByRole("table", { name: "Données" });
  for (const [r, row] of [["1", "0"], ["4", "1"]].entries()) for (const [c, value] of row.entries()) await table.getByLabel(`Ligne ${r + 1}, colonne ${c + 1}`, { exact: true }).fill(value);
  await page.getByLabel("Taux d'apprentissage").fill("0");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("strictement positif");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Mise à jour");
});

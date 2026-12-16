// Dérivation: rules, definition, tangent and its drawing.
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
  await page.goto(`${ORIGIN}/#/m/analyse/derivation`);
  await engineReady(page);
});

test("the definition, the tangent and the inspector", async ({ page }) => {
  await example(page, "Par la définition");
  await expect(explanation(page)).toContainText("taux d'accroissement");
  await expect(explanation(page).getByTestId("plane").getByTestId("curve")).not.toHaveCount(0);
  await explanation(page).locator("[data-v]").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await explanation(page).locator('[data-concept="nombre-derive"]').first().click();
  await expect(inspector).toContainText("Nombre dérivé");
});

test("practice with a wrong answer first", async ({ page }) => {
  await example(page, "Quotient et tangente");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const structure = practice.locator('[data-question="structure"]');
  await structure.locator('[data-option="product"]').click();
  await structure.getByTestId("validate").click();
  await expect(structure.locator("[data-verdict=incorrect]")).toBeVisible();
  await structure.locator('[data-option="quotient"]').click();
  await structure.getByTestId("validate").click();
  await expect(structure.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();
  const pieces = practice.locator('[data-question="pieces"]');
  await pieces.getByRole("textbox").nth(0).fill("2");
  await pieces.getByRole("textbox").nth(1).fill("1");
  await pieces.getByTestId("validate").click();
  await expect(pieces.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid input and a new exercise", async ({ page }) => {
  await page.getByRole("textbox", { name: "Fonction" }).fill("x*y");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
});

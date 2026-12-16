// Convexité: table of convexity, inflection points, practice.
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
  await page.goto(`${ORIGIN}/#/m/analyse/convexite`);
  await engineReady(page);
});

test("inflection points: table, curve, inspector", async ({ page }) => {
  await example(page, "Deux points d'inflexion");
  await expect(explanation(page).getByTestId("variation-table")).toBeVisible();
  await expect(explanation(page).getByTestId("plane").getByTestId("curve")).not.toHaveCount(0);
  await explanation(page).getByTestId("variation-table").locator("[data-v]").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await explanation(page).locator('[data-concept="convexe"]').first().click();
  await expect(inspector).toContainText("Fonction convexe");
});

test("practice with a wrong answer first", async ({ page }) => {
  await example(page, "Deux points d'inflexion");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const second = page.getByTestId("practice").locator('[data-question="second"]');
  await second.getByRole("textbox").fill("12x^2");
  await second.getByTestId("validate").click();
  await expect(second.locator("[data-verdict=incorrect]")).toBeVisible();
  await second.getByRole("textbox").fill("12x^2 - 12");
  await second.getByTestId("validate").click();
  await expect(second.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid input and a new exercise", async ({ page }) => {
  await page.getByRole("textbox", { name: "Fonction" }).fill("x + t");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
});

// Intégrales: recognised forms, the bracket, the area and practice.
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
  await page.goto(`${ORIGIN}/#/m/analyse/integrales`);
  await engineReady(page);
});

test("by parts: bracket, area, inspector", async ({ page }) => {
  await example(page, "Par parties avec une exponentielle");
  await expect(explanation(page)).toContainText("par parties");
  await expect(explanation(page)).toContainText("valeur moyenne");
  await expect(explanation(page).getByTestId("plane")).toBeVisible();
  await explanation(page).locator("[data-v]").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await explanation(page).locator('[data-concept="primitive"]').first().click();
  await expect(inspector).toContainText("Primitive");
});

test("practice with a wrong answer first", async ({ page }) => {
  await example(page, "La forme u'/u");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const form = practice.locator('[data-question="form"]');
  await form.locator('[data-option="parts"]').click();
  await form.getByTestId("validate").click();
  await expect(form.locator("[data-verdict=incorrect]")).toBeVisible();
  await form.locator('[data-option="log"]').click();
  await form.getByTestId("validate").click();
  await expect(form.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();
  const primitive = practice.locator('[data-question="primitive"]');
  await primitive.getByRole("textbox").fill("ln(x^2 + 3)");
  await primitive.getByTestId("validate").click();
  await expect(primitive.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid input, a function without a recognised primitive, a new exercise", async ({ page }) => {
  await page.getByRole("textbox", { name: "Fonction" }).fill("x + y");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByRole("textbox", { name: "Fonction" }).fill("exp(x^2)");
  await page.getByTestId("solve").click();
  await expect(explanation(page)).toContainText("ne reconnaît pas");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
});

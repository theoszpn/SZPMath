// Points critiques: system, Hessian, nature, practice.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const explanation = (page: Page) => page.getByTestId("explanation");

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

async function practise(page: Page) {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  return page.getByTestId("practice");
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/analyse/points-critiques`);
  await engineReady(page);
});

test("an example, the inspector on a value and on a key word", async ({ page }) => {
  await example(page, "Minimum et point selle");
  await expect(explanation(page)).toContainText("point selle");
  await explanation(page).locator("[data-v]").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await explanation(page).locator('[data-concept="point-critique"]').first().click();
  await expect(inspector).toContainText("Point critique");
});

test("practice with a wrong answer first", async ({ page }) => {
  await example(page, "Coût quadratique");
  const practice = await practise(page);
  const question = practice.locator('[data-question="point"]');
  await question.getByRole("textbox").nth(0).fill("0");
  await question.getByRole("textbox").nth(1).fill("0");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=incorrect]")).toBeVisible();
  await question.getByRole("textbox").nth(0).fill("3");
  await question.getByRole("textbox").nth(1).fill("1");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid input and a new exercise", async ({ page }) => {
  await page.getByRole("textbox", { name: "Fonction", exact: true }).fill("t^2");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toBeVisible();
  const practice = await practise(page);
  await page.getByTestId("new-exercise").click();
  await expect(practice.locator("[data-question]").first()).toBeVisible();
});

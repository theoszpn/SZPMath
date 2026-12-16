// Continuité: junctions, the constant, the inspector, practice.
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
  await page.goto(`${ORIGIN}/#/m/analyse/continuite`);
  await engineReady(page);
});

test("an example, the inspector on a value and on a key word", async ({ page }) => {
  await example(page, "Trois morceaux");
  await expect(explanation(page)).toContainText("discontinuité par saut");
  await explanation(page).locator("[data-v]").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await explanation(page).locator('[data-concept="discontinuite"]').first().click();
  await expect(inspector).toContainText("Discontinuité");
});

test("practice with a wrong answer first", async ({ page }) => {
  await example(page, "Trois morceaux");
  const practice = await practise(page);
  const question = practice.locator('[data-question="sides"]');
  await question.getByRole("textbox").nth(0).fill("2");
  await question.getByRole("textbox").nth(1).fill("2");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=incorrect]")).toBeVisible();
  await question.getByRole("textbox").nth(0).fill("1");
  await question.getByRole("textbox").nth(1).fill("1");
  await question.getByTestId("validate").click();
  await expect(question.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid input and a new exercise", async ({ page }) => {
  await page.getByRole("textbox", { name: "Premier morceau", exact: true }).fill("x*y");
  await page.getByRole("textbox", { name: "Deuxième morceau", exact: true }).fill("x");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toBeVisible();
  const practice = await practise(page);
  await page.getByTestId("new-exercise").click();
  await expect(practice.locator("[data-question]").first()).toBeVisible();
});

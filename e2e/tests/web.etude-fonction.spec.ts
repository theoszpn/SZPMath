// Étude de fonction, the model page of the analysis module: derivative, tableau de variations, curve.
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
  await page.goto(`${ORIGIN}/#/m/analyse/etude-fonction`);
  await engineReady(page);
});

test("a study with a forbidden value: table, curve, inspector", async ({ page }) => {
  await example(page, "Quotient avec une valeur interdite");
  await expect(explanation(page).getByTestId("variation-table")).toBeVisible();
  await expect(explanation(page).getByTestId("plane").getByTestId("curve")).toHaveCount(2);
  await expect(explanation(page)).toContainText("asymptote");
  await explanation(page).getByTestId("variation-table").locator("[data-v]").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await explanation(page).locator('[data-concept="domaine-definition"]').first().click();
  await expect(inspector).toContainText("Domaine de définition");
});

test("practice with a wrong answer first", async ({ page }) => {
  await example(page, "Polynôme : un maximum et un minimum");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const derivative = practice.locator('[data-question="derivative"]');
  await derivative.getByRole("textbox").fill("3x^2 - 6x");
  await derivative.getByTestId("validate").click();
  await expect(derivative.locator("[data-verdict=incorrect]")).toBeVisible();
  await derivative.getByRole("textbox").fill("3x^2 - 6x - 9");
  await derivative.getByTestId("validate").click();
  await expect(derivative.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();
  const zeros = practice.locator('[data-question="zeros"]');
  await zeros.getByRole("textbox").nth(0).fill("-1");
  await zeros.getByRole("textbox").nth(1).fill("3");
  await zeros.getByTestId("validate").click();
  await expect(zeros.locator("[data-verdict=correct]")).toBeVisible();
});

test("an invalid input, a function that cannot be studied, a new exercise", async ({ page }) => {
  await page.getByRole("textbox", { name: "Fonction" }).fill("x + y");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByRole("textbox", { name: "Fonction" }).fill("sin(x)");
  await page.getByTestId("solve").click();
  await expect(explanation(page)).toContainText("trigonométriques");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
});

test("the drawing stays at the top while the explanation scrolls, and can be detached", async ({ page }) => {
  await example(page, "Polynôme : un maximum et un minimum");
  const drawing = explanation(page).getByTestId("plane");
  await explanation(page).locator('[data-phase="conclusion"]').scrollIntoViewIfNeeded();
  await expect(drawing).toBeInViewport();
  await page.getByRole("button", { name: "Détacher le graphique" }).click();
  await expect(drawing).toHaveCount(1);
  await expect(explanation(page).locator('[data-kind="ef.drawing"]').getByTestId("plane")).toBeVisible();
  await page.getByRole("button", { name: "Épingler le graphique en haut" }).click();
  await expect(explanation(page).locator('[data-kind="ef.drawing"]').getByTestId("plane")).toHaveCount(0);
});

// The Lois discrètes page: the model, P(X = k) and events, E and V, practice.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";
import { expectNamed, expectNoSpill, expectStatement } from "./probabilites";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const explanation = (page: Page) => page.getByTestId("explanation");

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/probabilites/lois-discretes`);
  await engineReady(page);
});

test("a binomial example: model, event, moments, and a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Des flèches dans la cible");
  await expect(explanation(page)).toContainText("Quelle loi");
  await expect(explanation(page)).toContainText("tirage sans remise");
  await expect(explanation(page).locator('[data-kind="ld.event"]')).toHaveCount(1);
  await expect(explanation(page).locator('[data-chart="bars"]').first()).toBeVisible();
  await explanation(page).getByText("loi binomiale").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("indépendantes");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="ld.event"] [data-v]').last().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("Poisson goes through the complement, the geometric law is out of the course", async ({ page }) => {
  await example(page, "Des appels par minute");
  await expect(explanation(page)).toContainText("loi de Poisson");
  await example(page, "Attendre un premier succès");
  await expect(explanation(page)).toContainText("Hors programme");
});

test("an unreadable parameter is refused inline", async ({ page }) => {
  await example(page, "Des flèches dans la cible");
  await page.getByRole("textbox", { name: "p (probabilité de succès)" }).fill("1,5");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("strictement compris entre 0 et 1").first()).toBeVisible();
});

test("practice: the complement then the right probability", async ({ page }) => {
  await example(page, "Des flèches dans la cible");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const event = page.getByTestId("practice").locator('[data-question="event"]');
  await event.getByRole("textbox").fill("0,5518");
  await event.getByTestId("validate").click();
  await expect(event.locator("[data-verdict=incorrect]")).toContainText("événement contraire");
  await event.getByRole("textbox").fill("0,4482");
  await event.getByTestId("validate").click();
  await expect(event.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise starts with a situation to recognise, and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator('[data-question="model"]')).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Poisson");
});

test("the four laws are all readable, the fields are named on screen, and the conclusion gives the probability", async ({ page }) => {
  await example(page, "Des flèches dans la cible");
  await expectNoSpill(page);
  await expectNamed(page, "n (nombre d'épreuves)");
  await expectNamed(page, "p (probabilité de succès)");
  await expect(page.getByTestId("explanation").getByText("Pour cette loi,")).toContainText("0,4482");
});

test("the statement of a practice exercise shows the law and the event, or the situation", async ({ page }) => {
  await example(page, "Des flèches dans la cible");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await expectStatement(page);
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator('[data-question="model"]')).toBeVisible();
  await expectStatement(page);
  await expect(page.getByTestId("practice").locator('[class*="_statement_"]')).toContainText("P(");
});

test("a generated exercise does not show the law or its parameters in the form", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator('[data-question="model"]')).toBeVisible();
  await expect(page.getByText("Les données de l'exercice sont dans l'énoncé")).toBeVisible();
  await expect(page.getByText("Loi étudiée")).toHaveCount(0);
  await expect(page.getByRole("textbox", { name: /probabilité de succès|moyenne de la loi/ })).toHaveCount(0);
});

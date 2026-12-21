// The Lois continues page: densities, the normal law centred and reduced, the inverse reading, practice.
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
  await page.goto(`${ORIGIN}/#/m/probabilites/lois-continues`);
  await engineReady(page);
});

test("a normal example: sigma from the variance, centre and reduce, Phi, a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Une taille");
  await expect(explanation(page)).toContainText("L'écart-type");
  await expect(explanation(page)).toContainText("Centrer et réduire");
  await expect(explanation(page)).toContainText("règle du cours");
  await expect(explanation(page).locator('[data-kind="lc.phi"]')).toHaveCount(1);
  await explanation(page).getByText("centrant et réduisant").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("écart-type");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="lc.event"] [data-v]').last().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("uniform, exponential and the inverse reading", async ({ page }) => {
  await example(page, "Un temps d'attente");
  await expect(explanation(page)).toContainText("fonction de répartition");
  await example(page, "Une durée de vie");
  await expect(explanation(page)).toContainText("pas de mémoire");
  await example(page, "Un seuil à 90 %");
  await expect(explanation(page)).toContainText("Lecture inverse");
});

test("an unreadable parameter is refused inline", async ({ page }) => {
  await example(page, "Une taille");
  await page.getByRole("textbox", { name: "σ² (variance)" }).fill("-4");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("strictement positif").first()).toBeVisible();
});

test("practice: sigma, wrong with the variance then right", async ({ page }) => {
  await example(page, "Une taille");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const sigma = page.getByTestId("practice").locator('[data-question="sigma"]');
  await sigma.getByRole("textbox").fill("225");
  await sigma.getByTestId("validate").click();
  await expect(sigma.locator("[data-verdict=incorrect]")).toContainText("racine carrée");
  await sigma.getByRole("textbox").fill("15");
  await sigma.getByTestId("validate").click();
  await expect(sigma.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Centrer et réduire");
});

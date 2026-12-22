// The Lois continues page: densities, the normal law centred and reduced, the inverse reading, practice.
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

test("the fields are named on screen, the choices fit, and the conclusion answers the question", async ({ page }) => {
  await example(page, "Une taille");
  await expectNoSpill(page);
  await expectNamed(page, "σ² (variance)");
  await expect(page.getByTestId("explanation").getByText("Pour cette loi,")).toContainText("0,68");
  await example(page, "Un seuil à 90 %");
  await expectNoSpill(page);
  await expect(page.getByTestId("explanation").getByText("La valeur cherchée")).toBeVisible();
});

test("the statement of a practice exercise gives the law and what is asked", async ({ page }) => {
  await example(page, "Une taille");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await expectStatement(page);
});

test("the pinned drawing writes its numbers inside the window and large enough to be read", async ({ page }) => {
  await example(page, "Une taille");
  const tick = page.getByTestId("plane").locator("text").filter({ hasText: /^0,0\d+$/ }).first();
  await expect(tick).toBeVisible();
  const [figure, label] = await Promise.all([page.getByTestId("plane").boundingBox(), tick.boundingBox()]);
  expect(label!.x).toBeGreaterThanOrEqual(figure!.x);
  const size = await tick.evaluate((node) => (node.getBoundingClientRect().height));
  expect(size).toBeGreaterThan(8);
});

// The Variable aléatoire discrète page: a law as a table, its moments, an event, practice.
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
  await page.goto(`${ORIGIN}/#/m/probabilites/variable-discrete`);
  await engineReady(page);
});

test("an example is explained: law, moments, event, and a value opens the inspector", async ({ page }) => {
  await example(page, "Un jeu de tickets");
  await expect(explanation(page)).toContainText("Est-ce bien une loi");
  await expect(explanation(page)).toContainText("formule de Koenig");
  await expect(explanation(page).locator('[data-kind="vd.event"]')).toHaveCount(1);
  await expect(explanation(page).locator('[data-chart="bars"]').first()).toBeVisible();
  await explanation(page).getByText("formule de Koenig").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("Koenig");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="pb.expectation"] [data-v]').last().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("a missing probability is deduced", async ({ page }) => {
  await example(page, "Une probabilité manquante");
  await expect(explanation(page)).toContainText("Une probabilité manque");
});

test("a table that is not a law is explained, not refused", async ({ page }) => {
  await example(page, "Un tableau qui n'est pas une loi");
  await expect(explanation(page)).toContainText("n'est pas une loi de probabilité");
  await expect(explanation(page).locator('[data-kind="pb.expectation"]')).toHaveCount(0);
});

test("an unreadable probability is refused inline", async ({ page }) => {
  await example(page, "Probabilités décimales");
  const table = page.getByRole("table").first();
  await table.getByRole("textbox").nth(1).fill("3");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("compris entre 0 et 1").first()).toBeVisible();
});

test("practice: a wrong then a right expectation", async ({ page }) => {
  await example(page, "Un jeu de tickets");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const mean = practice.locator('[data-question="mean"]');
  await mean.getByRole("textbox").fill("2");
  await mean.getByTestId("validate").click();
  await expect(mean.locator("[data-verdict=incorrect]")).toContainText("multipliées par leurs probabilités");
  await mean.getByRole("textbox").fill("1");
  await mean.getByTestId("validate").click();
  await expect(mean.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Espérance");
});

test("the event value is named on screen, and the conclusion gives the probability of the event", async ({ page }) => {
  await example(page, "Un jeu de tickets");
  await expectNoSpill(page);
  await expectNamed(page, "Valeur (borne inférieure pour « entre »)");
  await expect(page.getByTestId("explanation").getByText("Pour cette loi,")).toContainText("0,4");
});

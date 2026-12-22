// The Moyenne d'échantillon page: the law of the mean, centre and reduce with σ/√n, the loi des grands nombres, practice.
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
  await page.goto(`${ORIGIN}/#/m/probabilites/moyenne-echantillon`);
  await engineReady(page);
});

test("an example: condition, law of the mean, centre and reduce, the illustration; a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Des pièces en série");
  await expect(explanation(page)).toContainText("La condition sur la taille");
  await expect(explanation(page)).toContainText("La loi de la moyenne d'échantillon");
  await expect(explanation(page)).toContainText("Centrer et réduire");
  await expect(explanation(page)).toContainText("Plus l'échantillon grandit");
  await explanation(page).getByText("théorème limite central").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("moyenne");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="me.event"] [data-v]').last().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("a variance is converted, and a small sample is warned about", async ({ page }) => {
  await example(page, "Un temps de trajet moyen");
  await expect(explanation(page)).toContainText("L'écart-type de la population");
  await example(page, "Un petit échantillon");
  await expect(explanation(page)).toContainText("n'est plus garantie");
});

test("an unreadable size is refused inline", async ({ page }) => {
  await example(page, "Des pièces en série");
  await page.getByRole("textbox", { name: "n (taille de l'échantillon)" }).fill("1");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("entier supérieur ou égal à 2").first()).toBeVisible();
});

test("practice: the standard error, wrong with sigma then right", async ({ page }) => {
  await example(page, "Des pièces en série");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const se = page.getByTestId("practice").locator('[data-question="se"]');
  await se.getByRole("textbox").fill("0,6");
  await se.getByTestId("validate").click();
  await expect(se.locator("[data-verdict=incorrect]")).toContainText("écart-type de la population");
  await se.getByRole("textbox").fill("0,05");
  await se.getByTestId("validate").click();
  await expect(se.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Centrer et réduire");
});

test("the fields are named on screen, and the statement of an exercise gives the data and the event", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await expectNoSpill(page);
  await expectNamed(page, "n (taille de l'échantillon)");
  await expectStatement(page);
});

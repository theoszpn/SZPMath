// The Khi-deux, Student, Fisher page: definition, a probability, a quantile, the density, practice.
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
  await page.goto(`${ORIGIN}/#/m/probabilites/khi2-student-fisher`);
  await engineReady(page);
});

test("a quantile example: definition, reading rule, a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Un seuil du khi-deux");
  await expect(explanation(page)).toContainText("Définition de la loi");
  await expect(explanation(page)).toContainText("Le quantile");
  await explanation(page).getByText("degrés de liberté").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("degrés de liberté");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="ksf.quantile"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("Student and Fisher examples", async ({ page }) => {
  await example(page, "Une probabilité de Student");
  await expect(explanation(page)).toContainText("probabilité critique");
  await example(page, "Un rapport de variances");
  await expect(explanation(page)).toContainText("L'ordre compte");
});

test("an unreadable number of degrees of freedom is refused inline", async ({ page }) => {
  await example(page, "Un seuil du khi-deux");
  await page.getByRole("textbox", { name: "Degrés de liberté k" }).fill("0");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("entier entre 1 et 200").first()).toBeVisible();
});

test("practice: degrees of freedom, wrong with n then right", async ({ page }) => {
  await example(page, "Une probabilité de Student");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const df = page.getByTestId("practice").locator('[data-question="df"]');
  await df.getByRole("textbox").fill("13");
  await df.getByTestId("validate").click();
  await expect(df.locator("[data-verdict=incorrect]")).toContainText("taille de l'échantillon");
  await df.getByRole("textbox").fill("12");
  await df.getByTestId("validate").click();
  await expect(df.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Khi-deux");
});

test("the fields are named on screen, the choices fit, and the statement of an exercise says what is asked", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await expectNoSpill(page);
  await expectStatement(page);
});

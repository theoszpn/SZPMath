// The Optimisation sans contrainte page: gradient, critical points, Hessian and nature.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");
const QUADRATIC = "Minimum d'un polynôme du second degré";

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/optimisation/sans-contrainte`);
  await engineReady(page);
});

test("an example is solved through the gradient and the Hessian", async ({ page }) => {
  await example(page, QUADRATIC);
  for (const title of ["Calculer le gradient", "Résoudre le système ∇f = 0", "Calculer la matrice hessienne", "Déterminer la nature de chaque point", "Situer les points sur les lignes de niveau"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="sc.point"]')).toHaveCount(1);
  await expect(explanation(page).getByTestId("plane").locator('path[data-role="level"]').first()).toBeAttached();
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("est un minimum local");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("minimum global");
});

test("the other examples: a saddle point, an exponential, one variable", async ({ page }) => {
  await example(page, "Deux points critiques, dont un point selle");
  await expect(explanation(page).locator('[data-kind="sc.point"]')).toHaveCount(2);
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("est un point selle");
  await expect(explanation(page).getByTestId("plane").locator("[data-point]")).toHaveCount(2);
  await example(page, "Maximum avec une exponentielle");
  await expect(explanation(page)).toContainText("Une exponentielle n'est jamais nulle");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("est un maximum local");
  await example(page, "Une variable : la dérivée seconde s'annule");
  await expect(explanation(page)).toContainText("La dérivée ne change pas de signe");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("un minimum local");
});

test("the inspector opens on a point of the drawing and on a key word", async ({ page }) => {
  await example(page, QUADRATIC);
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).getByTestId("plane").getByRole("button", { name: "M_1" }).locator("circle").first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Valeur de la fonction");
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
  await explanation(page).locator('[data-concept="point-critique"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("Un point critique d'une fonction");
});

test("practice: the gradient, the critical point, det and Tr, the nature, the value", async ({ page }) => {
  await example(page, QUADRATIC);
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const fill = async (id: string, values: string[]) => {
    const question = practice.locator(`[data-question="${id}"]`);
    for (const [i, value] of values.entries()) await question.getByRole("textbox").nth(i).fill(value);
    await question.getByTestId("validate").click();
    return question;
  };

  await expect((await fill("gradient", ["4x + 2y - 8", "2x + 2y - 6"])).locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();
  await expect((await fill("point", ["1", "2"])).locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();
  await expect((await fill("det", ["4", "6"])).locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const nature = practice.locator('[data-question="nature"]');
  await nature.locator('[data-option="max"]').click();
  await nature.getByTestId("validate").click();
  await expect(nature.locator("[data-verdict=incorrect]")).toContainText("La trace est positive");
  await nature.locator('[data-option="min"]').click();
  await nature.getByTestId("validate").click();
  await expect(nature.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  await expect((await fill("value", ["5"])).locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("an invalid input is explained", async ({ page }) => {
  await page.getByLabel("Fonction", { exact: true }).fill("x + z");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("Utilisez x et y");
  await page.getByLabel("Fonction", { exact: true }).fill("x^2 + y^2 - 4x");
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("est un minimum local");
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Nature d'un point critique");
});

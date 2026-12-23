// The Cramer page: built on the shared skeleton, with the shared determinant method.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");
const unknowns = (page: Page) => explanation(page).locator('section[data-kind="cramer.unknown"]');

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/cramer`);
  await engineReady(page);
});

test("a typed system is solved from the keyboard", async ({ page }) => {
  const system = page.getByRole("group", { name: "Système à résoudre" });
  await expect(system.getByRole("textbox")).toHaveCount(12);
  const entries = ["1", "", "", "2", "", "1", "", "-1", "", "", "1", "3"];
  for (const [i, value] of entries.entries()) await system.getByRole("textbox").nth(i).fill(value);
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toContainText("son unique solution est");
  await expect(unknowns(page)).toHaveCount(3);
});

test("each kind of system reaches its conclusion", async ({ page }) => {
  await example(page, "Deux équations");
  await expect(explanation(page)).toContainText("il a donc une unique solution");
  await expect(unknowns(page)).toHaveCount(2);
  await example(page, "Trois inconnues, solution entière");
  await expect(unknowns(page)).toHaveCount(3);
  await expect(explanation(page)).toContainText("On peut aussi résoudre ce système par le");
  await example(page, "Trois inconnues, solution fractionnaire");
  await expect(unknowns(page)).toHaveCount(3);
  await example(page, "Avec un paramètre");
  await expect(explanation(page)).toContainText("valeurs du paramètre");
  await expect(unknowns(page)).toHaveCount(2);
});

test("a zero determinant is explained, not refused", async ({ page }) => {
  await example(page, "Déterminant nul");
  await expect(explanation(page)).toContainText("les formules ne s'appliquent pas");
  await expect(explanation(page)).toContainText("une infinité de solutions");
  await expect(explanation(page)).toContainText("Pivot de Gauss");
  await expect(unknowns(page)).toHaveCount(0);
});

test("a D_i step shows the replaced column, folds its minors, and every value can be inspected", async ({ page }) => {
  await example(page, "Trois inconnues, solution entière");
  const first = unknowns(page).first();
  await expect(first.locator('[data-kind="det.minor"]').first()).toBeAttached();
  await expect(first.locator('[data-kind="det.minor"]').first()).not.toHaveAttribute("open", "");
  await example(page, "Deux équations");
  // The value of x_1 in its own step opens the inspector on the quotient that produced it.
  await unknowns(page).first().locator("[data-v]").last().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("practice: D, the type of system, each D_i, then the solution", async ({ page }) => {
  await example(page, "Deux équations");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const determinant = practice.locator('[data-question="D"]');
  await determinant.getByRole("textbox").fill("17");
  await determinant.getByTestId("validate").click();
  await expect(determinant.locator("[data-verdict=incorrect]")).toContainText("le signe est faux");
  await determinant.getByRole("textbox").fill("-17");
  await determinant.getByTestId("validate").click();
  await expect(determinant.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const kind = practice.locator('[data-question="cramer"]');
  await kind.locator('[data-option="yes"]').click();
  await kind.getByTestId("validate").click();
  await expect(kind.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const numerators = practice.locator('[data-question="Di"]');
  await numerators.getByRole("textbox").nth(0).fill("17");
  await numerators.getByRole("textbox").nth(1).fill("-34");
  await numerators.getByTestId("validate").click();
  await expect(numerators.locator("[data-verdict=incorrect]")).toContainText("mauvaise colonne");
  await numerators.getByRole("textbox").nth(0).fill("-34");
  await numerators.getByRole("textbox").nth(1).fill("17");
  await numerators.getByTestId("validate").click();
  await expect(numerators.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const solution = practice.locator('[data-question="solution"]');
  await solution.getByRole("textbox").nth(0).fill("-34");
  await solution.getByRole("textbox").nth(1).fill("-1");
  await solution.getByTestId("validate").click();
  await expect(solution.locator("[data-verdict=incorrect]")).toContainText("il reste à le diviser");
  await solution.getByRole("textbox").nth(0).fill("2");
  await solution.getByTestId("validate").click();
  await expect(solution.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Les formules");
});

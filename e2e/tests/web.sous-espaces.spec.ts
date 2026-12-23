// The sous-espaces page: the three conditions really verified, counter-examples, a basis, practice.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");
const section = (page: Page, kind: string) => explanation(page).locator(`section[data-kind="${kind}"]`);

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/sous-espaces`);
  await engineReady(page);
});

test("a typed equation is studied from the keyboard", async ({ page }) => {
  await page.getByLabel("Équation 1", { exact: true }).fill("x + y = 2z");
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toContainText("La troisième condition est remplie");
  await expect(section(page, "sousespaces.basis")).toHaveCount(1);
});

test("equations can be added up to three and removed, and the space can change", async ({ page }) => {
  const add = page.getByRole("button", { name: "Ajouter une équation" });
  await add.click();
  await add.click();
  await expect(add).toBeDisabled();
  await expect(page.getByLabel("Équation 3", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Retirer la dernière équation" }).click();
  await expect(page.getByLabel("Équation 3", { exact: true })).toHaveCount(0);
  await page.getByRole("radiogroup", { name: "Espace" }).getByText("R⁴").click();
  await page.getByLabel("Équation 1", { exact: true }).fill("x + t = y");
  await page.getByLabel("Équation 2", { exact: true }).fill("z = 2x - t");
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toContainText("de dimension");
});

test("a linear example has its three conditions, then its basis and dimension", async ({ page }) => {
  await example(page, "Un plan de R³");
  for (const kind of ["sousespaces.zero", "sousespaces.sum", "sousespaces.scalar", "sousespaces.system", "sousespaces.basis"]) {
    await expect(section(page, kind)).toHaveCount(1);
  }
  await expect(explanation(page)).toContainText("La première condition est remplie");
  await expect(explanation(page)).toContainText("La deuxième condition est remplie");
  await expect(explanation(page)).toContainText("La troisième condition est remplie");
  await expect(explanation(page)).toContainText("Une base de");
  await expect(explanation(page)).toContainText("de dimension");
  await example(page, "Une droite de R³ par deux équations");
  await expect(explanation(page)).toContainText("est un sous-espace vectoriel de");
});

test("an affine set stops at the zero vector", async ({ page }) => {
  await example(page, "Un ensemble affine");
  await expect(explanation(page)).toContainText("n'est pas vérifiée par le vecteur nul");
  await expect(explanation(page)).toContainText("ne définit jamais un sous-espace");
  await expect(section(page, "sousespaces.zero")).toHaveCount(1);
  await expect(section(page, "sousespaces.sum")).toHaveCount(0);
  await expect(section(page, "sousespaces.basis")).toHaveCount(0);
});

test("a non-linear set gets a counter-example that is checked in the set", async ({ page }) => {
  await example(page, "Un ensemble non linéaire");
  await expect(explanation(page)).toContainText("On trouve deux éléments");
  await expect(explanation(page)).toContainText("leur somme");
  await expect(section(page, "sousespaces.sum")).toHaveCount(1);
  await expect(section(page, "sousespaces.scalar")).toHaveCount(0);
  await expect(section(page, "sousespaces.basis")).toHaveCount(0);
});

test("a value and a key word open the inspector", async ({ page }) => {
  await example(page, "Un plan de R³");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await section(page, "sousespaces.zero").locator("[data-v]").first().click();
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  // From the keyboard: the floating inspector may lie over the first sentence.
  await explanation(page).locator("[data-concept]").first().press("Enter");
  await expect(inspector.getByTestId("concept-view")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(inspector).toBeHidden();
});

test("an equation with an unknown name is flagged while typing", async ({ page }) => {
  await page.getByLabel("Équation 1", { exact: true }).fill("x + w = 0");
  await expect(page.getByText("« w » n'est pas reconnu.")).toBeVisible();
});

test("practice: the conditions, the type of set, the dimension, then a basis", async ({ page }) => {
  await example(page, "Une droite de R²");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const conditions = practice.locator('[data-question="conditions"]');
  await conditions.locator('[data-option="zero"]').click();
  await conditions.getByTestId("validate").click();
  await expect(conditions.locator("[data-verdict=incorrect]")).toContainText("mal classée");
  await conditions.locator('[data-option="sum"]').click();
  await conditions.locator('[data-option="scalar"]').click();
  await conditions.getByTestId("validate").click();
  await expect(conditions.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const subspace = practice.locator('[data-question="subspace"]');
  await subspace.locator('[data-option="no"]').click();
  await subspace.getByTestId("validate").click();
  await expect(subspace.locator("[data-verdict=incorrect]")).toContainText("trois conditions sont vérifiées");
  await subspace.locator('[data-option="yes"]').click();
  await subspace.getByTestId("validate").click();
  await expect(subspace.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const dimension = practice.locator('[data-question="dimension"]');
  await dimension.getByRole("textbox").fill("2");
  await dimension.getByTestId("validate").click();
  await expect(dimension.locator("[data-verdict=incorrect]")).toContainText("dimension de l'espace entier");
  await dimension.getByRole("textbox").fill("1");
  await dimension.getByTestId("validate").click();
  await expect(dimension.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const basis = practice.locator('[data-question="basis"]');
  await basis.getByRole("textbox").nth(0).fill("1");
  await basis.getByRole("textbox").nth(1).fill("1");
  await basis.getByTestId("validate").click();
  await expect(basis.locator("[data-verdict=incorrect]")).toContainText("n'est pas un vecteur de");
  await basis.getByRole("textbox").nth(1).fill("3");
  await basis.getByTestId("validate").click();
  await expect(basis.locator("[data-verdict=valid-alternative]")).toContainText("n'est pas unique");
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Les trois conditions");
});

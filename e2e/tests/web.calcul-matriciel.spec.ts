// The Calcul matriciel page: built on the shared skeleton and the shared matrix components.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");
const coefficients = (page: Page) => explanation(page).locator('[data-kind="calcul.coefficient"]');

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/calcul-matriciel`);
  await engineReady(page);
});

test("the form only asks for what the operation uses", async ({ page }) => {
  const operation = page.getByRole("combobox", { name: "Opération", exact: true });
  await expect(page.getByRole("group", { name: "Matrice B" })).toHaveCount(1);
  await operation.selectOption("transpose");
  await expect(page.getByRole("group", { name: "Matrice A" })).toHaveCount(1);
  await expect(page.getByRole("group", { name: "Matrice B" })).toHaveCount(0);
  await operation.selectOption("scalar");
  await expect(page.getByRole("textbox", { name: "Le réel λ" })).toBeVisible();
  await operation.selectOption("power");
  await expect(page.getByRole("textbox", { name: "Exposant k (de 2 à 5)" })).toBeVisible();
});

test("a sum is explained with one detailed coefficient", async ({ page }) => {
  await example(page, "Somme de deux matrices");
  await expect(explanation(page)).toContainText("La somme est donc définie");
  await expect(explanation(page)).toContainText("Le résultat est une matrice de taille");
  await expect(explanation(page)).toContainText("On obtient");
});

test("a product is explained ligne par colonne, one coefficient at a time", async ({ page }) => {
  await example(page, "Produit de 2×3 par 3×2");
  await expect(coefficients(page)).toHaveCount(4);
  await expect(coefficients(page).first()).toHaveAttribute("open", "");
  const second = coefficients(page).nth(1);
  await expect(second).not.toHaveAttribute("open", "");
  await second.locator("summary").click();
  await expect(second).toHaveAttribute("open", "");
  await expect(second).toContainText("ligne 1 de");
  // The product is not commutative: both orders exist here and differ.
  await expect(explanation(page)).toContainText("pas commutatif");
});

test("a value opens the inspector on the computation of its coefficient", async ({ page }) => {
  await example(page, "Produit de 2×3 par 3×2");
  await coefficients(page).first().locator("summary").first().getByRole("button").click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toContainText("Coefficient de la matrice");
  await expect(inspector.getByTestId("value-view")).toContainText("19");
});

test("an impossible product is a result: the sizes are compared and the reason is given", async ({ page }) => {
  await example(page, "Produit impossible");
  await expect(explanation(page)).toContainText("n'est donc pas défini");
  await expect(explanation(page)).toContainText("il n'y a pas de résultat à calculer");
  await expect(explanation(page)).toContainText("le produit");
  await expect(coefficients(page)).toHaveCount(0);
});

test("a power is computed by successive products", async ({ page }) => {
  await example(page, "Puissance d'une matrice 2×2");
  await expect(explanation(page).locator('[data-kind="calcul.power"]')).toHaveCount(2);
  await expect(coefficients(page)).toHaveCount(8);
  await expect(coefficients(page).first()).not.toHaveAttribute("open", "");
});

test("practice: is it defined, the size, then the matrix", async ({ page }) => {
  await example(page, "Produit de 2×3 par 3×2");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const possible = practice.locator('[data-question="possible"]');
  await possible.locator('[data-option="no"]').click();
  await possible.getByTestId("validate").click();
  await expect(possible.locator("[data-verdict=incorrect]")).toContainText("Elle est bien définie");
  await possible.locator('[data-option="yes"]').click();
  await possible.getByTestId("validate").click();
  await expect(possible.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const size = practice.locator('[data-question="size"]');
  await size.getByRole("textbox", { name: "Nombre de lignes" }).fill("3");
  await size.getByRole("textbox", { name: "Nombre de colonnes" }).fill("2");
  await size.getByTestId("validate").click();
  await expect(size.locator("[data-verdict=incorrect]")).toContainText("Ce n'est pas la bonne taille");
  await size.getByRole("textbox", { name: "Nombre de lignes" }).fill("2");
  await size.getByTestId("validate").click();
  await expect(size.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const answer = practice.locator('[data-question="result"]');
  const cells = answer.getByRole("textbox");
  await expect(cells).toHaveCount(4);
  for (const [i, value] of ["1", "2", "3", "4"].entries()) await cells.nth(i).fill(value);
  await answer.getByTestId("validate").click();
  await expect(answer.locator("[data-verdict=incorrect]")).toContainText("Au moins un coefficient est faux");
  for (const [i, value] of ["19", "-6", "-3", "11"].entries()) await cells.nth(i).fill(value);
  await answer.getByTestId("validate").click();
  await expect(answer.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Propriétés");
});

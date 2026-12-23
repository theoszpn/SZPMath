// The linear maps page: three tasks on the shared skeleton, with the Gauss elimination and the matrix products as folded details.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");
const coordinates = (page: Page) => explanation(page).locator('[data-kind="applin.coordinate"]');
const coefficients = (page: Page) => explanation(page).locator('[data-kind="applin.coefficient"]');

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/applications-lineaires`);
  await engineReady(page);
});

test("a typed matrix is studied from the keyboard", async ({ page }) => {
  const matrix = page.getByRole("group", { name: "Matrice A de l'application" });
  await expect(matrix.getByRole("textbox")).toHaveCount(9);
  for (const [i, value] of ["1", "", "", "", "1", "", "", "", "1"].entries()) await matrix.getByRole("textbox").nth(i).fill(value);
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toContainText("est donc bijective");
  await expect(explanation(page).locator('[data-kind="applin.kernel"]')).toBeVisible();
});

test("the form follows the task", async ({ page }) => {
  const task = page.getByRole("radiogroup", { name: "Tâche" });
  await task.getByText("Image de u").click();
  await expect(page.getByRole("group", { name: "Vecteur u" }).getByRole("textbox")).toHaveCount(3);
  await task.getByText("Nouvelle base").click();
  await expect(page.getByRole("group", { name: "Nouvelle base : les colonnes de P" }).getByRole("textbox")).toHaveCount(9);
  await expect(page.getByRole("group", { name: "Matrice A de l'application" }).getByRole("textbox")).toHaveCount(9);
  await task.getByText("Noyau et image").click();
  await expect(page.getByRole("group", { name: "Nouvelle base : les colonnes de P" })).toHaveCount(0);
});

test("the image of a vector is a product, coordinate by coordinate", async ({ page }) => {
  await example(page, "Image d'un vecteur");
  await expect(explanation(page)).toContainText("L'image du vecteur est");
  await expect(coordinates(page)).toHaveCount(2);
  await expect(coordinates(page).first()).toHaveAttribute("open", "");
  await expect(coordinates(page).nth(1)).not.toHaveAttribute("open", "");
  await coordinates(page).nth(1).locator("summary").click();
  await expect(coordinates(page).nth(1)).toHaveAttribute("open", "");
});

test("each kind of map reaches its conclusion", async ({ page }) => {
  await example(page, "Noyau de dimension 1");
  await expect(explanation(page)).toContainText("de dimension 1");
  await expect(explanation(page)).toContainText("n'est pas injective");
  await expect(explanation(page)).toContainText("n'est pas surjective");
  await example(page, "Application bijective");
  await expect(explanation(page)).toContainText("est donc bijective");
  await expect(explanation(page)).toContainText("Vérification par le théorème du rang");
  await example(page, "Surjective, non injective");
  await expect(explanation(page)).toContainText("est surjective : son rang");
  await expect(explanation(page)).toContainText("n'est pas injective");
  await expect(explanation(page)).toContainText("de dimension 2");
  await example(page, "Injective, non surjective");
  await expect(explanation(page)).toContainText("est injective : son noyau est réduit");
  await expect(explanation(page)).toContainText("n'est pas surjective");
  await example(page, "Changement de base");
  await expect(explanation(page)).toContainText("Dans la nouvelle base, la matrice de");
  await expect(coefficients(page)).toHaveCount(8);
  await expect(coefficients(page).first()).not.toHaveAttribute("open", "");
});

test("the elimination of the kernel is a folded detail that opens with a click", async ({ page }) => {
  await example(page, "Noyau de dimension 1");
  const elimination = explanation(page).locator('[data-kind="applin.kernel"] [data-kind="gauss.elimination"]').first();
  await expect(elimination).toBeAttached();
  await expect(elimination).not.toHaveAttribute("open", "");
  await elimination.locator("summary").click();
  await expect(elimination).toHaveAttribute("open", "");
});

test("a coordinate value opens the inspector on its computation", async ({ page }) => {
  await example(page, "Image d'un vecteur");
  await coordinates(page).first().locator("summary").first().getByRole("button").click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("a family that is not a basis is explained, not refused", async ({ page }) => {
  await example(page, "Changement de base");
  const basis = page.getByRole("group", { name: "Nouvelle base : les colonnes de P" }).getByRole("textbox");
  for (const [i, value] of ["1", "2", "2", "4"].entries()) await basis.nth(i).fill(value);
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toContainText("ne forment pas une base");
  await expect(coefficients(page)).toHaveCount(0);
});

test("a letter in the matrix is refused with a message", async ({ page }) => {
  const matrix = page.getByRole("group", { name: "Matrice A de l'application" });
  await matrix.getByRole("textbox").first().fill("m");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByRole("alert")).toContainText("Cette page demande des nombres");
});

test("practice: dimension of the kernel, a basis, the rank, then the nature", async ({ page }) => {
  await example(page, "Noyau de dimension 1");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const dimension = practice.locator('[data-question="kernel_dimension"]');
  await dimension.getByRole("textbox").fill("2");
  await dimension.getByTestId("validate").click();
  await expect(dimension.locator("[data-verdict=incorrect]")).toContainText("Vous avez donné le rang");
  await dimension.getByRole("textbox").fill("1");
  await dimension.getByTestId("validate").click();
  await expect(dimension.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const basis = practice.locator('[data-question="kernel_basis"]');
  const cells = basis.getByRole("textbox");
  await expect(cells).toHaveCount(3);
  for (const [i, value] of ["1", "1", "1"].entries()) await cells.nth(i).fill(value);
  await basis.getByTestId("validate").click();
  await expect(basis.locator("[data-verdict=incorrect]")).toContainText("n'est pas dans le noyau");
  for (const [i, value] of ["2", "-2", "-2"].entries()) await cells.nth(i).fill(value);
  await basis.getByTestId("validate").click();
  await expect(basis.locator("[data-verdict=valid-alternative]")).toContainText("autre base du noyau");
  await practice.getByRole("button", { name: "Suivant" }).click();

  const rank = practice.locator('[data-question="rank"]');
  await rank.getByRole("textbox").fill("3");
  await rank.getByTestId("validate").click();
  await expect(rank.locator("[data-verdict=incorrect]")).toContainText("Le rang n'est pas le nombre de lignes");
  await rank.getByRole("textbox").fill("2");
  await rank.getByTestId("validate").click();
  await expect(rank.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const nature = practice.locator('[data-question="nature"]');
  await nature.locator('[data-option="injective"]').click();
  await nature.getByTestId("validate").click();
  await expect(nature.locator("[data-verdict=incorrect]")).toContainText("Revoyez l'injectivité");
  await nature.locator('[data-option="injective"]').click();
  await nature.getByTestId("validate").click();
  await expect(nature.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("practice on a change of basis recognises the wrong order", async ({ page }) => {
  await example(page, "Changement de base");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const answer = page.getByTestId("practice").locator('[data-question="new_matrix"]');
  const cells = answer.getByRole("textbox");
  await expect(cells).toHaveCount(4);
  // A = [[4, -2], [1, 1]] and P = [[1, 2], [1, 1]]: P^-1 A P = [[2, 0], [0, 3]], while P A P^-1 = [[-6, 12], [-6, 11]].
  for (const [i, value] of ["-6", "12", "-6", "11"].entries()) await cells.nth(i).fill(value);
  await answer.getByTestId("validate").click();
  await expect(answer.locator("[data-verdict=incorrect]")).toContainText("Vous avez calculé");
  for (const [i, value] of ["2", "0", "0", "3"].entries()) await cells.nth(i).fill(value);
  await answer.getByTestId("validate").click();
  await expect(answer.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Changement de base");
});

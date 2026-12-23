// The Déterminant page: built on the shared skeleton, with the shared determinant method.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/determinant`);
  await engineReady(page);
});

test("a typed matrix is explained from the keyboard", async ({ page }) => {
  const matrix = page.getByRole("group", { name: "Matrice A" });
  await expect(matrix.getByRole("textbox")).toHaveCount(9);
  for (const [i, value] of ["3", "", "", "4", "5", "", "2", "-1", "1"].entries()) await matrix.getByRole("textbox").nth(i).fill(value);
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toContainText("triangulaire inférieure");
  await expect(explanation(page)).toContainText("Le déterminant de");
});

test("each method is chosen when it applies", async ({ page }) => {
  await example(page, "Ordre 2");
  await expect(explanation(page).getByRole("heading", { name: "Déterminant d'ordre 2" })).toBeVisible();
  await example(page, "Ordre 3, sans zéro");
  await expect(explanation(page)).toContainText("suivant la première colonne");
  await expect(explanation(page).locator('[data-kind="det.minor"]')).toHaveCount(3);
  await example(page, "Ordre 3, une colonne presque vide");
  await expect(explanation(page).locator('[data-kind="det.minor"]')).toHaveCount(1);
  await example(page, "Faire apparaître un zéro");
  await expect(explanation(page)).toContainText("ne change pas le déterminant");
  await example(page, "Avec un paramètre");
  await expect(explanation(page)).toContainText("valeurs du paramètre");
});

test("minors of minors are folded, open on demand, and every minor can be inspected", async ({ page }) => {
  await example(page, "Ordre 4");
  const minors = explanation(page).locator('[data-kind="det.minor"]');
  await expect(minors).toHaveCount(4);
  const nested = minors.nth(1);
  await expect(nested).not.toHaveAttribute("open", "");
  await nested.locator("summary").click();
  await expect(nested).toHaveAttribute("open", "");
  // A minor's value, in its title, opens the inspector on the step that computed it (and does not fold the minor).
  const outer = minors.first();
  await outer.locator("summary").first().getByRole("button").click();
  await expect(outer).toHaveAttribute("open", "");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toContainText("Déterminant");
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("practice: the line, the cofactors, then the value", async ({ page }) => {
  await example(page, "Ordre 3, une colonne presque vide");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const line = practice.locator('[data-question="line"]');
  await line.locator('[data-option="row:0"]').click();
  await line.getByTestId("validate").click();
  await expect(line.locator('[data-verdict="valid-alternative"]')).toContainText("La méthode du cours prend");
  await practice.getByRole("button", { name: "Suivant" }).click();

  const cofactors = practice.locator('[data-question="cofactors"]');
  await cofactors.getByRole("textbox").fill("-7");
  await cofactors.getByTestId("validate").click();
  await expect(cofactors.locator("[data-verdict=incorrect]")).toContainText("Vous avez donné les mineurs");
  await cofactors.getByRole("textbox").fill("7");
  await cofactors.getByTestId("validate").click();
  await expect(cofactors.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const value = practice.locator('[data-question="value"]');
  await value.getByTestId("validate").click();
  await expect(value.locator("[data-verdict=incorrect]")).toBeVisible();
  await value.getByRole("textbox").fill("28");
  await value.getByTestId("validate").click();
  await expect(value.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Ce qui simplifie le calcul");
});

test("a long expansion stays inside the explanation", async ({ page }) => {
  const matrix = page.getByRole("group", { name: "Matrice A" });
  for (const [i, value] of ["512", "230", "640", "430", "310", "720", "388", "415", "650"].entries()) await matrix.getByRole("textbox").nth(i).fill(value);
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toContainText("Le déterminant de");
  const excess = await page.evaluate(() => {
    const box = document.querySelector<HTMLElement>('[data-testid="explanation"]')!;
    return Math.max(box.scrollWidth - box.clientWidth, document.documentElement.scrollWidth - document.documentElement.clientWidth);
  });
  expect(excess).toBeLessThanOrEqual(1);
});

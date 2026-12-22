// The Khi-deux d'indépendance page: margins, expected counts, merging, V de Cramer, decision, practice, invalid input.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const explanation = (page: Page) => page.getByTestId("explanation");

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/stat-inferentielle/khi2-independance`);
  await engineReady(page);
});

test("payment and age: the whole déroulement, a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Moyen de paiement et âge");
  for (const heading of ["Ce que l'on teste", "Dresser le tableau avec ses marges", "Calculer les effectifs théoriques", "Calculer la distance du khi-deux", "Mesurer l'intensité du lien (V de Cramer)", "Décision par la p-valeur"]) {
    await expect(explanation(page)).toContainText(heading);
  }
  await expect(explanation(page)).toContainText("on peut affirmer que les deux variables ne sont pas indépendantes");
  await explanation(page).getByText("tableau de contingence", { exact: true }).first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("Tableau de contingence");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="ts.pvalue"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("a small table is merged; the homogeneity switch changes the wording", async ({ page }) => {
  await example(page, "Un petit tableau à regrouper");
  await expect(explanation(page)).toContainText("Après regroupement");
  await example(page, "Deux ateliers, trois niveaux");
  await expect(explanation(page)).toContainText("la même dans tous les groupes");
  await expect(explanation(page)).toContainText("rien ne permet d'affirmer que la répartition n'est pas la même");
});

test("a negative count is refused inline", async ({ page }) => {
  await example(page, "Un traitement et la guérison");
  await page.getByRole("table").first().getByRole("textbox").nth(9).fill("-4");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("entier positif ou nul").first()).toBeVisible();
});

test("practice: the observed count given as the expected one, then right", async ({ page }) => {
  await example(page, "Un traitement et la guérison");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const expected = page.getByTestId("practice").locator('[data-question="expected"]');
  await expected.getByRole("textbox").fill("46");
  await expected.getByTestId("validate").click();
  await expect(expected.locator("[data-verdict=incorrect]")).toContainText("recopié l'effectif observé");
  await expected.getByRole("textbox").fill("42");
  await expected.getByTestId("validate").click();
  await expect(expected.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Intensité du lien");
});

test("a wide table scrolls by itself: focusing the last column does not move the form", async ({ page }) => {
  await example(page, "Moyen de paiement et âge");
  const table = page.getByRole("table").first();
  await table.getByRole("textbox").nth(6).focus(); // first row, last column
  const shifted = await page.getByRole("button", { name: "Tester l'indépendance" }).evaluate((button) => {
    let el: HTMLElement | null = button;
    while (el && el.scrollWidth <= el.clientWidth) el = el.parentElement;
    return el ? el.scrollLeft : 0;
  });
  expect(shifted).toBe(0);
});

test("nothing typed yet: the page says what to type, and the curve's numbers are not clipped", async ({ page }) => {
  await page.getByRole("button", { name: "Tester l'indépendance" }).click();
  await expect(page.getByText("au moins deux lignes et deux colonnes").first()).toBeVisible();
  await example(page, "Moyen de paiement et âge");
  const clipped = await page.locator("svg", { has: page.locator("text") }).evaluateAll((svgs) =>
    svgs.flatMap((svg) => [...svg.querySelectorAll("text")].filter((text) => text.getBoundingClientRect().left < svg.getBoundingClientRect().left - 0.5).map((text) => text.textContent)));
  expect(clipped).toEqual([]);
});

// The Programmation linéaire page: the model page of the Optimisation module (vertex method).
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
  await page.goto(`${ORIGIN}/#/m/optimisation/programmation-lineaire`);
  await engineReady(page);
});

test("an example is solved by the vertex method", async ({ page }) => {
  await example(page, "Maximum à l'intersection de deux contraintes");
  for (const title of ["Tracer les droites et la région admissible", "Calculer les sommets", "Lire la solution optimale", "Repérer les contraintes saturées"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="pl.vertex"]')).toHaveCount(4);
  await expect(explanation(page).locator('[data-kind="pl.rejected"]')).toContainText("est hors de la région");
  const figures = explanation(page).getByTestId("plane");
  await expect(figures).toHaveCount(2);
  await expect(figures.first().locator('[data-role="region"]')).toHaveCount(1);
  await expect(figures.first().locator('line[data-role="constraint"]')).toHaveCount(2);
  await expect(figures.nth(1).locator("[data-point]")).toHaveCount(4);
  await expect(figures.nth(1).locator('line[data-role="level"]')).toHaveCount(1);
  await expect(explanation(page).locator("table").first().locator("tbody tr")).toHaveCount(4);
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("Le maximum de");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("44");
  await expect(explanation(page)).toContainText("sont saturées");
});

test("a typed programme is solved from the keyboard", async ({ page }) => {
  await page.getByLabel("Fonction objectif", { exact: true }).fill("3x + 2y");
  await page.getByLabel("Contrainte 1", { exact: true }).fill("x + y <= 8");
  await page.getByLabel("Contrainte 2", { exact: true }).fill("x <= 5");
  await page.getByRole("button", { name: "Ajouter une contrainte" }).click();
  await page.getByLabel("Contrainte 3", { exact: true }).fill("y ≤ 6");
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page).locator('[data-kind="pl.vertex"]')).toHaveCount(5);
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("21");
  await expect(explanation(page)).toContainText("Une contrainte dont la marge n'est pas nulle");
});

test("the inspector opens on a point of the drawing and on a key word", async ({ page }) => {
  await example(page, "Maximum à l'intersection de deux contraintes");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).getByTestId("plane").nth(1).getByRole("button", { name: "B" }).locator("circle").first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Valeur de la fonction objectif");
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
  await explanation(page).locator('[data-concept="region-admissible"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("région réalisable");
});

test("special cases end with an explained result", async ({ page }) => {
  await example(page, "Problème non borné");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("Le problème n'est pas borné");
  await example(page, "Contraintes incompatibles");
  await expect(explanation(page)).toContainText("la région admissible est vide");
  await example(page, "Solution optimale non unique");
  await expect(explanation(page)).toContainText("La solution optimale n'est pas unique");
  await example(page, "Sommet à coordonnées non entières");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("En écriture décimale");
  await example(page, "Minimum sur une région non bornée");
  await expect(explanation(page)).toContainText("Elle n'est pas bornée");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("Le minimum de");
});

test("practice: the vertices, the crossing, the optimum, the saturated constraints", async ({ page }) => {
  await example(page, "Maximum à l'intersection de deux contraintes");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const vertices = practice.locator('[data-question="vertices"]');
  await expect(vertices.locator("[data-option]")).toHaveCount(6);
  for (const id of ["0", "1", "2", "3", "4", "5"]) await vertices.locator(`[data-option="${id}"]`).click();
  await vertices.getByTestId("validate").click();
  await expect(vertices.locator("[data-verdict=incorrect]")).toContainText("ne vérifie pas toutes les contraintes");
  for (const id of ["2", "5"]) await vertices.locator(`[data-option="${id}"]`).click();
  await vertices.getByTestId("validate").click();
  await expect(vertices.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const vertex = practice.locator('[data-question="vertex"]');
  await vertex.getByRole("textbox").nth(0).fill("4");
  await vertex.getByRole("textbox").nth(1).fill("6");
  await vertex.getByTestId("validate").click();
  await expect(vertex.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const optimum = practice.locator('[data-question="optimum"]');
  for (const [i, value] of ["7", "0", "35"].entries()) await optimum.getByRole("textbox").nth(i).fill(value);
  await optimum.getByTestId("validate").click();
  await expect(optimum.locator("[data-verdict=incorrect]")).toContainText("un autre sommet donne une meilleure valeur");
  for (const [i, value] of ["4", "6", "44"].entries()) await optimum.getByRole("textbox").nth(i).fill(value);
  await optimum.getByTestId("validate").click();
  await expect(optimum.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const saturated = practice.locator('[data-question="saturated"]');
  await saturated.locator('[data-option="0"]').click();
  await saturated.getByTestId("validate").click();
  await expect(saturated.locator("[data-verdict=incorrect]")).toContainText("Il en manque");
  await saturated.locator('[data-option="1"]').click();
  await saturated.getByTestId("validate").click();
  await expect(saturated.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("an invalid input is explained", async ({ page }) => {
  await page.getByLabel("Contrainte 1", { exact: true }).fill("x + y < 4");
  await expect(page.getByText("une inégalité stricte n'est pas acceptée")).toBeVisible();
  await page.getByLabel("Fonction objectif", { exact: true }).fill("x*y");
  await page.getByLabel("Contrainte 1", { exact: true }).fill("x + y <= 4");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("n'est pas linéaire");
});

test("a new exercise, the formula sheet, and the module in the shell", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Méthode des sommets");
  await page.keyboard.press("Escape");
  await page.goto(`${ORIGIN}/#/m/stat-descriptive/tableaux-graphiques`);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Tableaux et graphiques");
  await expect(page.getByText("Cette page est en construction")).toBeVisible();
});

test("the plane drawing shows level curves and arrows (gallery)", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/galerie`);
  const plane = page.getByTestId("plane");
  await expect(plane.locator('path[data-role="level"]')).toHaveCount(3);
  await expect(plane.locator('polygon[data-role="gradient"]')).toHaveCount(1);
  await expect(plane.getByText("M")).toBeVisible();
});

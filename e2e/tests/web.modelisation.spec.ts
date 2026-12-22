// The Modélisation page: a word problem turned into a linear programme in three stages.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");
const field = (page: Page, name: string) => page.getByLabel(name, { exact: true });

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/optimisation/modelisation`);
  await engineReady(page);
});

test("an example shows its statement and is modelled in three stages", async ({ page }) => {
  await example(page, "Atelier de poterie : gain maximal");
  await expect(page.getByTestId("statement")).toContainText("Une potière fabrique des bols et des vases");
  for (const title of ["Choisir les variables de décision", "Écrire le gain à maximiser", "Traduire chaque contrainte", "Ajouter les contraintes de signe", "Rassembler le programme linéaire"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="mod.constraint"]')).toHaveCount(2);
  await expect(explanation(page)).toContainText("ne doit pas dépasser la quantité disponible");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("7x1 + 12x2");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("x1 + 3x2 <= 45");
});

test("the margin and the needs examples", async ({ page }) => {
  await example(page, "Bougies : marge à partir du prix de vente");
  await expect(explanation(page).getByRole("heading", { name: "Écrire la marge à maximiser" })).toBeVisible();
  await expect(explanation(page).locator('[data-kind="mod.constraint"]')).toHaveCount(3);
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("7x1 + 4x2");
  await example(page, "Jardinerie : coût minimal");
  await expect(explanation(page).getByRole("heading", { name: "Écrire le coût à minimiser" })).toBeVisible();
  await expect(explanation(page)).toContainText("au moins la quantité exigée");
});

test("a typed problem is modelled from the keyboard", async ({ page }) => {
  await field(page, "Nom du produit 1").fill("Gâteau");
  await field(page, "Unité du produit 1").fill("gâteaux");
  await field(page, "Nom du produit 2").fill("Tarte");
  await field(page, "Unité du produit 2").fill("tartes");
  await field(page, "Gain par unité du produit 1").fill("5");
  await field(page, "Gain par unité du produit 2").fill("4");
  await field(page, "Nom de la ressource 1").fill("Œufs");
  await field(page, "Ligne 1, colonne 1").fill("3");
  await field(page, "Ligne 1, colonne 2").fill("2");
  await field(page, "Ligne 1, colonne 3").fill("24");
  await page.getByRole("button", { name: "Retirer cette ligne" }).nth(1).click();
  await expect(field(page, "Nom de la ressource 2")).toHaveCount(0);
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page).locator('[data-kind="mod.constraint"]')).toHaveCount(1);
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("3x1 + 2x2 <= 24");
});

test("the inspector opens on a value and on a key word", async ({ page }) => {
  await example(page, "Atelier de poterie : gain maximal");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-kind="mod.constraint"]').first().locator("button[data-v]").first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Quantité disponible ou exigée");
  await explanation(page).locator('[data-concept="variables-de-decision"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("Les quantités que l'on peut choisir");
});

test("practice: the objective, the constraints, the sign constraints", async ({ page }) => {
  await example(page, "Atelier de poterie : gain maximal");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const objective = practice.locator('[data-question="objective"]');
  await objective.getByRole("textbox").fill("12x1 + 7x2");
  await objective.getByTestId("validate").click();
  await expect(objective.locator("[data-verdict=incorrect]")).toContainText("Les deux coefficients sont échangés");
  await objective.getByRole("textbox").fill("7x1 + 12x2");
  await objective.getByTestId("validate").click();
  await expect(objective.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const first = practice.locator('[data-question="constraint-0"]');
  await first.getByRole("textbox").nth(0).fill("x1 + 3x2");
  await first.getByRole("textbox").nth(1).fill("45");
  await first.getByTestId("validate").click();
  await expect(first.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const second = practice.locator('[data-question="constraint-1"]');
  await second.getByRole("textbox").nth(0).fill("x1 + x2");
  await second.getByRole("textbox").nth(1).fill("19");
  await second.getByTestId("validate").click();
  await expect(second.locator("[data-verdict=valid-alternative]")).toContainText("multipliée par un nombre positif");
  await practice.getByRole("button", { name: "Suivant" }).click();

  const signs = practice.locator('[data-question="signs"]');
  await signs.locator('[data-option="positive"]').click();
  await signs.getByTestId("validate").click();
  await expect(signs.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("an invalid input is explained", async ({ page }) => {
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("Donnez un nom à chacun des deux produits");
  await example(page, "Atelier de poterie : gain maximal");
  await field(page, "Gain par unité du produit 1").fill("beaucoup");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(field(page, "Gain par unité du produit 1")).toHaveAttribute("aria-invalid", "true");
});

test("a new exercise comes with its statement, and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await expect(page.getByTestId("statement")).toContainText("Modélisez ce problème");
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Les trois temps");
});

test("at a small window the data table stays inside the input column", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 680 });
  await example(page, "Atelier de poterie : gain maximal");
  const widths = await page.evaluate(() => {
    const table = document.querySelector("table")!.closest("div")!;
    const column = table.parentElement!;
    return { table: table.getBoundingClientRect().right, column: column.getBoundingClientRect().right };
  });
  expect(widths.table).toBeLessThanOrEqual(widths.column + 1);
});

// The Multiplicateurs de Lagrange page: a function of two or three variables under one equality constraint.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");
const conclusion = (page: Page) => explanation(page).locator('[data-phase="conclusion"]');

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/optimisation/lagrange`);
  await engineReady(page);
});

test("an example is solved with the Lagrangian", async ({ page }) => {
  await example(page, "Somme de carrés sous une contrainte linéaire");
  for (const title of ["Écrire le lagrangien", "Écrire le système", "Résoudre le système", "Interpréter le multiplicateur λ"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page)).toContainText("on exprime chaque variable en fonction de λ");
  const figure = explanation(page).getByTestId("plane");
  await expect(figure).toHaveCount(1);
  await expect(figure.locator('path[data-role="constraint"]')).toHaveCount(1);
  await expect(figure.locator("[data-point]")).toHaveCount(1);
  const nature = explanation(page).locator('[data-kind="lag.nature"]');
  await expect(nature).not.toHaveAttribute("open", "");
  await nature.locator("summary").first().click();
  await expect(nature).toContainText("est un minimum sous la contrainte");
  await expect(explanation(page)).toContainText("Autre convention acceptée");
  await expect(conclusion(page)).toContainText("25");
  await expect(conclusion(page)).toContainText("minimum sous la contrainte");
});

test("three variables, and several critical points", async ({ page }) => {
  await example(page, "Boîte sans couvercle de volume imposé");
  await expect(explanation(page)).toContainText("on les égale deux à deux");
  await expect(explanation(page).getByTestId("plane")).toHaveCount(0);
  await expect(conclusion(page)).toContainText("48");
  await example(page, "Deux points critiques sur un cercle");
  await expect(explanation(page).locator("table").first().locator("tbody tr")).toHaveCount(2);
  await expect(explanation(page).getByTestId("plane").locator("[data-point]")).toHaveCount(2);
  await expect(conclusion(page)).toContainText("la plus grande valeur");
});

test("a typed problem is solved from the keyboard", async ({ page }) => {
  await page.getByLabel("Fonction à optimiser", { exact: true }).fill("x*y");
  await page.getByLabel("Contrainte d'égalité", { exact: true }).fill("x + y = 12");
  await page.keyboard.press("Control+Enter");
  await expect(conclusion(page)).toContainText("36");
  await expect(conclusion(page)).toContainText("maximum sous la contrainte");
});

test("the inspector opens on a point of the drawing and on a key word", async ({ page }) => {
  await example(page, "Somme de carrés sous une contrainte linéaire");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).getByTestId("plane").getByRole("button", { name: "M" }).locator("circle").first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Valeur de la fonction objectif");
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
  await explanation(page).locator('[data-concept="lagrangien"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("change de signe");
});

test("practice: the equations, the point, the value, the multiplier, one more unit", async ({ page }) => {
  await example(page, "Somme de carrés sous une contrainte linéaire");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const next = () => practice.getByRole("button", { name: "Suivant" }).click();

  const equations = practice.locator('[data-question="equations"]');
  await equations.getByRole("textbox").nth(0).fill("2x + 3lambda");
  await equations.getByRole("textbox").nth(1).fill("2y + 3lambda");
  await equations.getByTestId("validate").click();
  await expect(equations.locator("[data-verdict=incorrect]")).toContainText("Au moins une dérivée");
  await equations.getByRole("textbox").nth(1).fill("2y + 4lambda");
  await equations.getByTestId("validate").click();
  await expect(equations.locator("[data-verdict=correct]")).toBeVisible();
  await next();

  const point = practice.locator('[data-question="point"]');
  await point.getByRole("textbox").nth(0).fill("3");
  await point.getByRole("textbox").nth(1).fill("4");
  await point.getByTestId("validate").click();
  await expect(point.locator("[data-verdict=correct]")).toBeVisible();
  await next();

  const value = practice.locator('[data-question="value"]');
  await value.getByRole("textbox").fill("25");
  await value.getByTestId("validate").click();
  await expect(value.locator("[data-verdict=correct]")).toBeVisible();
  await next();

  const multiplier = practice.locator('[data-question="multiplier"]');
  await multiplier.getByRole("textbox").fill("2");
  await multiplier.getByTestId("validate").click();
  await expect(multiplier.locator('[data-verdict="valid-alternative"]')).toContainText("elle est opposée");
  await next();

  const effect = practice.locator('[data-question="effect"]');
  await effect.getByRole("textbox").fill("2");
  await effect.getByTestId("validate").click();
  await expect(effect.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("an invalid input is explained", async ({ page }) => {
  await page.getByLabel("Fonction à optimiser", { exact: true }).fill("x*y");
  await page.getByLabel("Contrainte d'égalité", { exact: true }).fill("x + y <= 4");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("contrainte d'égalité");
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("La méthode");
});

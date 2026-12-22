// The Descente de gradient page: two variables, a starting point, a step and a few iterations.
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
  await page.goto(`${ORIGIN}/#/m/optimisation/descente-gradient-2d`);
  await engineReady(page);
});

test("an example makes one iteration", async ({ page }) => {
  await example(page, "Une itération sur une fonction quadratique");
  for (const title of [/Calculer le gradient/, /Itération 1/, /Récapituler et dessiner le chemin/]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="dg2.iteration"]')).toContainText("La valeur a diminué");
  await expect(explanation(page).locator("table tbody tr")).toHaveCount(2);
  const figure = explanation(page).getByTestId("plane");
  await expect(figure.locator('polygon[data-role="path"]')).toHaveCount(1);
  await expect(figure.locator("[data-point]")).toHaveCount(3);
  await expect(conclusion(page)).toContainText("0,28");
  await expect(conclusion(page)).toContainText("La fonction a diminué");
});

test("later iterations are folded, and a step too large is reported", async ({ page }) => {
  await example(page, "Quatre itérations vers le minimum");
  await expect(explanation(page).locator('[data-kind="dg2.iteration"]')).toHaveCount(4);
  await expect(explanation(page).locator('details[data-kind="dg2.detail"]')).toHaveCount(2);
  await expect(explanation(page).locator('details[data-kind="dg2.detail"][open]')).toHaveCount(0);
  await example(page, "Un pas trop grand");
  await expect(explanation(page)).toContainText("La fonction a augmenté au lieu de diminuer");
  await expect(conclusion(page)).toContainText("le pas choisi est trop grand");
});

test("a typed function is solved from the keyboard", async ({ page }) => {
  await page.getByLabel("Fonction à minimiser", { exact: true }).fill("x^2 + y^2");
  await page.getByLabel("Première coordonnée du départ").fill("2");
  await page.getByLabel("Seconde coordonnée du départ").fill("1");
  await page.getByLabel("Pas η", { exact: true }).fill("0,25");
  await page.getByLabel("Nombre d'itérations", { exact: true }).selectOption("2");
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page).locator('[data-kind="dg2.iteration"]')).toHaveCount(2);
  await expect(conclusion(page)).toContainText("0,3125");
});

test("the inspector opens on a point of the drawing and on a key word", async ({ page }) => {
  await example(page, "Une itération sur une fonction quadratique");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).locator('[data-concept="descente-gradient"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("Une méthode qui diminue une fonction");
  await explanation(page).getByTestId("plane").getByRole("button", { name: "M_1", exact: true }).locator("circle").first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Valeur de la fonction");
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("practice: the gradient, the new point, the new value, the comparison", async ({ page }) => {
  await example(page, "Une itération sur une fonction quadratique");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const gradient = practice.locator('[data-question="gradient"]');
  await gradient.getByRole("textbox").nth(0).fill("4");
  await gradient.getByRole("textbox").nth(1).fill("8");
  await gradient.getByTestId("validate").click();
  await expect(gradient.locator("[data-verdict=incorrect]")).toContainText("Dérivez par rapport à chaque variable");
  await gradient.getByRole("textbox").nth(1).fill("4");
  await gradient.getByTestId("validate").click();
  await expect(gradient.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const point = practice.locator('[data-question="point"]');
  await point.getByRole("textbox").nth(0).fill("3,4");
  await point.getByRole("textbox").nth(1).fill("2,4");
  await point.getByTestId("validate").click();
  await expect(point.locator("[data-verdict=incorrect]")).toContainText("Vous avez ajouté");
  await point.getByRole("textbox").nth(0).fill("13/5");
  await point.getByRole("textbox").nth(1).fill("1,6");
  await point.getByTestId("validate").click();
  await expect(point.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const value = practice.locator('[data-question="value"]');
  await value.getByRole("textbox").fill("0,28");
  await value.getByTestId("validate").click();
  await expect(value.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const decrease = practice.locator('[data-question="decrease"]');
  await decrease.locator('[data-option="down"]').click();
  await decrease.getByTestId("validate").click();
  await expect(decrease.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("an invalid input is explained", async ({ page }) => {
  await page.getByLabel("Fonction à minimiser", { exact: true }).fill("x^2 + y^2");
  await page.getByLabel("Pas η", { exact: true }).fill("-0,1");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("Le pas doit être strictement positif");
  await page.getByLabel("Pas η", { exact: true }).fill("0,1");
  await page.getByLabel("Fonction à minimiser", { exact: true }).fill("exp(x) + y");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("accepte les polynômes");
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("La règle");
});

test("the two coordinates of the starting point are labelled on screen", async ({ page }) => {
  await expect(page.getByText("Première coordonnée du départ", { exact: true })).toBeVisible();
  await expect(page.getByText("Seconde coordonnée du départ", { exact: true })).toBeVisible();
});

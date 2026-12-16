// The Prix fictifs page: a linear programme solved again with another right-hand side, and the ratios.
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
  await page.goto(`${ORIGIN}/#/m/optimisation/prix-fictifs`);
  await engineReady(page);
});

test("an example is solved twice and the price of each constraint is read", async ({ page }) => {
  await example(page, "Une unité de plus sur une ressource saturée");
  for (const title of ["Calculer les sommets du programme de départ", "Comparer les deux valeurs optimales", "Donner le prix fictif de chaque contrainte", "Vérifier avec les gradients"]) {
    await expect(explanation(page).getByRole("heading", { name: title })).toBeVisible();
  }
  await expect(explanation(page).locator('[data-kind="pf.vertex"]')).toHaveCount(1);
  await expect(explanation(page).getByTestId("plane")).toHaveCount(1);
  await expect(explanation(page).getByTestId("plane").locator("[data-point]")).toHaveCount(2);
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("le maximum de");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("Le prix fictif de la contrainte");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("En écriture décimale");
});

test("an unused resource, a large change and the ratios each say what happens", async ({ page }) => {
  await example(page, "Contrainte non saturée : prix fictif nul");
  await expect(explanation(page)).toContainText("a un prix fictif nul");
  await example(page, "Grande variation : l'optimum change de contraintes");
  await expect(explanation(page)).toContainText("ne vaut que pour de petites variations");
  await example(page, "Coût minimal : un besoin qui augmente");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("le minimum de");
  await example(page, "Une contrainte, trois variables");
  await expect(explanation(page).locator('[data-kind="pf.ratios"] tbody tr')).toHaveCount(3);
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("150");
  await example(page, "Coût par unité de besoin");
  await expect(explanation(page).locator('[data-phase="conclusion"]')).toContainText("Le minimum de");
});

test("the inspector opens on a point of the drawing and on a key word", async ({ page }) => {
  await example(page, "Une unité de plus sur une ressource saturée");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await explanation(page).getByTestId("plane").getByRole("button", { name: "B'", exact: true }).locator("circle").first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Valeur de la fonction objectif");
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
  // The floating inspector may cover the word: it is closed before the next click.
  await inspector.getByRole("button", { name: "Fermer" }).click();
  await explanation(page).locator('[data-concept="prix-fictif"]').first().click();
  await expect(inspector.getByTestId("concept-view")).toContainText("valeur duale");
});

test("practice: the new vertex, the new value, the price", async ({ page }) => {
  await example(page, "Une unité de plus sur une ressource saturée");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const vertex = practice.locator('[data-question="vertex"]');
  await vertex.getByRole("textbox").nth(0).fill("4");
  await vertex.getByRole("textbox").nth(1).fill("6");
  await vertex.getByTestId("validate").click();
  await expect(vertex.locator("[data-verdict=incorrect]")).toContainText("ancien point optimal");
  await vertex.getByRole("textbox").nth(0).fill("3,8");
  await vertex.getByRole("textbox").nth(1).fill("6,6");
  await vertex.getByTestId("validate").click();
  await expect(vertex.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const value = practice.locator('[data-question="value"]');
  await value.getByRole("textbox").fill("45,4");
  await value.getByTestId("validate").click();
  await expect(value.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const price = practice.locator('[data-question="price"]');
  await price.getByRole("textbox").fill("7/5");
  await price.getByTestId("validate").click();
  await expect(price.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("an invalid input is explained", async ({ page }) => {
  await page.getByLabel("Contrainte 1", { exact: true }).fill("x + y < 4");
  await expect(page.getByText("une inégalité stricte n'est pas acceptée")).toBeVisible();
  await page.getByLabel("Fonction objectif", { exact: true }).fill("x + y");
  await page.getByLabel("Contrainte 1", { exact: true }).fill("x + y <= 4");
  await page.getByLabel("Variation du second membre", { exact: true }).fill("0");
  await page.getByTestId("solve").click();
  await expect(page.getByRole("alert")).toContainText("différente de zéro");
});

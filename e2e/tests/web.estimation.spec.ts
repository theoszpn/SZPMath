// The Estimation page: point estimate, quantile, standard error, interval, reading, practice and an invalid level.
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
  await page.goto(`${ORIGIN}/#/m/stat-inferentielle/estimation`);
  await engineReady(page);
});

test("a mean: the whole déroulement, a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Le poids moyen de colis");
  for (const heading of ["Ce que l'on estime", "Estimer le paramètre", "Lire le quantile", "Construire l'intervalle", "Largeur de l'intervalle"]) {
    await expect(explanation(page)).toContainText(heading);
  }
  await expect(explanation(page)).toContainText("Lecture correcte");
  await explanation(page).getByText("intervalle de confiance", { exact: true }).first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("Intervalle de confiance");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="es.interval"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("a small series uses Student; a variance offers the exact khi-deux interval", async ({ page }) => {
  await example(page, "Un petit échantillon de durées");
  await expect(explanation(page)).toContainText("loi de Student");
  await expect(explanation(page)).toContainText("suppose que la population suit une loi normale");
  await example(page, "La dispersion d'un procédé");
  await expect(explanation(page)).toContainText("L'intervalle exact du khi-deux");
});

test("a level of 1 is refused inline", async ({ page }) => {
  await example(page, "Le poids moyen de colis");
  await page.getByRole("textbox", { name: "Niveau de confiance β" }).fill("1");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("compris strictement entre 0 et 1").first()).toBeVisible();
});

test("practice: the estimate, then a quantile read at the wrong level, then right", async ({ page }) => {
  await example(page, "Le poids moyen de colis");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const estimate = practice.locator('[data-question="estimate"]');
  await estimate.getByRole("textbox").fill("12,4");
  await estimate.getByTestId("validate").click();
  await expect(estimate.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();
  const quantile = practice.locator('[data-question="quantile"]');
  await quantile.getByRole("textbox").fill("1,6449");
  await quantile.getByTestId("validate").click();
  await expect(quantile.locator("[data-verdict=incorrect]")).toContainText("niveau");
  await quantile.getByRole("textbox").fill("1,96");
  await quantile.getByTestId("validate").click();
  await expect(quantile.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Quantiles usuels");
});

test("the parameter is a list and every summary value has a visible label", async ({ page }) => {
  await expect(page.getByRole("combobox", { name: "Paramètre à estimer" })).toBeVisible();
  await expect(page.getByText("Taille de l'échantillon n", { exact: true })).toBeVisible();
  await expect(page.getByText("Moyenne observée", { exact: true })).toBeVisible();
  await page.getByRole("combobox", { name: "Paramètre à estimer" }).selectOption({ label: "Une proportion" });
  await expect(page.getByPlaceholder("ex. 0,35 ou 7/20")).toBeVisible();
});

test("the interval drawing is a number line named after the parameter", async ({ page }) => {
  await example(page, "Le poids moyen de colis");
  await expect(explanation(page).locator("svg text", { hasText: /^m$/ })).toHaveCount(1);
});

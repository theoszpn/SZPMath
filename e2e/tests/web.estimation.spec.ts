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

test("practice: the half-width given as a bound, then the right interval", async ({ page }) => {
  await example(page, "Le poids moyen de colis");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const interval = page.getByTestId("practice").locator('[data-question="interval"]');
  const boxes = interval.getByRole("textbox");
  await boxes.nth(0).fill("0,6533");
  await boxes.nth(1).fill("0,6533");
  await interval.getByTestId("validate").click();
  await expect(interval.locator("[data-verdict=incorrect]")).toContainText("demi-largeur");
  await boxes.nth(0).fill("11,7467");
  await boxes.nth(1).fill("13,0533");
  await interval.getByTestId("validate").click();
  await expect(interval.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Quantiles usuels");
});

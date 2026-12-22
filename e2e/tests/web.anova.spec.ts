// The ANOVA page: sums of squares, the analysis-of-variance table, the Fisher decision, practice.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";
import { expectNoOverflow, expectStatement } from "./stat-inf";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const explanation = (page: Page) => page.getByTestId("explanation");

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/stat-inferentielle/anova`);
  await engineReady(page);
});

test("an example: the sums of squares, the table, both decision rules, the inspector", async ({ page }) => {
  await example(page, "Trois recettes de pain");
  for (const heading of ["Les moyennes des groupes", "La variabilité entre les groupes", "La variabilité à l'intérieur des groupes", "La table d'analyse de la variance", "La statistique de Fisher", "Décision par la p-valeur"]) {
    await expect(explanation(page)).toContainText(heading);
  }
  await expect(explanation(page)).toContainText("au moins une moyenne diffère, pas laquelle");
  await explanation(page).getByText("loi de Fisher", { exact: true }).first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("Loi de Fisher");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="an.inter"] [data-v]').last().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("a summary per group gives the same déroulement without the values", async ({ page }) => {
  await example(page, "Trois ateliers (résumé)");
  await expect(explanation(page)).toContainText("se déduit des deux autres");
  await expect(explanation(page)).toContainText("La table d'analyse de la variance");
});

test("an unreadable risk is refused inline", async ({ page }) => {
  await example(page, "Trois recettes de pain");
  await page.getByRole("textbox", { name: "Seuil α" }).fill("0,7");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("au plus égal à 0,5").first()).toBeVisible();
});

test("practice: the groups swapped, then right", async ({ page }) => {
  await example(page, "Trois recettes de pain");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const inter = page.getByTestId("practice").locator('[data-question="inter"]');
  await inter.getByRole("textbox").fill("42");
  await inter.getByTestId("validate").click();
  await expect(inter.locator("[data-verdict=incorrect]")).toContainText("échangé");
  await inter.getByRole("textbox").fill("97,6");
  await inter.getByTestId("validate").click();
  await expect(inter.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Sommes de carrés");
});

test("the form: choices and risk fit, the observations table scrolls inside its block", async ({ page }) => {
  await expectNoOverflow(page, { table: true });
  await expect(page.getByText("Seuil α", { exact: true }).first()).toBeVisible();
  await page.getByRole("radiogroup", { name: "Données" }).getByText("Résumé par groupe").click();
  await expectNoOverflow(page);
});

test("practice shows the observations of each group", async ({ page }) => {
  await example(page, "Trois recettes de pain");
  await expect(explanation(page)).toContainText("Les observations de chaque groupe");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await expectStatement(page);
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Explication").click();
  await example(page, "Trois ateliers (résumé)");
  await expect(explanation(page)).toContainText("L'effectif, la moyenne et la variance de chaque groupe");
});

test("the sums of squares are written in roman type", async ({ page }) => {
  await example(page, "Trois recettes de pain");
  await expect(explanation(page).locator(".katex .mathrm").first()).toBeVisible();
  await expect(explanation(page).locator('[data-kind="an.inter"] .katex-html').first()).toContainText("SCEinter");
});

// The Tests de conformité page: hypotheses, statistic, decision by critical value and by p-value, conclusion, practice.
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
  await page.goto(`${ORIGIN}/#/m/stat-inferentielle/tests-conformite`);
  await engineReady(page);
});

test("an example: the whole déroulement, a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Des pots de confiture");
  for (const heading of ["Les hypothèses", "La statistique de test", "Le seuil et la zone de rejet", "Décision par la valeur critique", "Décision par la p-valeur"]) {
    await expect(explanation(page)).toContainText(heading);
  }
  await expect(explanation(page)).toContainText("on rejette");
  await expect(explanation(page)).toContainText("on peut affirmer que la moyenne de la population est différente de 250");
  await explanation(page).getByText("zone de rejet", { exact: true }).first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("Zone de rejet");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="ts.pvalue"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("a small sample uses Student and is warned about; a one-sided test names its side", async ({ page }) => {
  await example(page, "Un petit échantillon (Student)");
  await expect(explanation(page)).toContainText("loi de Student");
  await expect(explanation(page)).toContainText("suppose que la population suit une loi normale");
  await example(page, "Les appels d'un standard");
  await expect(explanation(page)).toContainText("unilatéral, à droite");
});

test("a proportion keeps H0: not rejecting is not proving", async ({ page }) => {
  await example(page, "Un taux de défauts");
  await expect(explanation(page)).toContainText("on ne rejette pas");
  await expect(explanation(page)).toContainText("rien ne permet d'affirmer");
});

test("an unreadable risk is refused inline", async ({ page }) => {
  await example(page, "Des pots de confiture");
  await page.getByRole("textbox", { name: "Seuil α" }).fill("0,7");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("au plus égal à 0,5").first()).toBeVisible();
});

test("practice: the statistic with the wrong sign, then right", async ({ page }) => {
  await example(page, "Des pots de confiture");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const statistic = page.getByTestId("practice").locator('[data-question="statistic"]');
  await statistic.getByRole("textbox").fill("2,375");
  await statistic.getByTestId("validate").click();
  await expect(statistic.locator("[data-verdict=incorrect]")).toContainText("Le signe compte");
  await statistic.getByRole("textbox").fill("-2,375");
  await statistic.getByTestId("validate").click();
  await expect(statistic.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Statistiques de test");
});

test("the form: every field has its visible label and nothing is cut, for each parameter", async ({ page }) => {
  for (const [param, label] of [["Moyenne", "Moyenne observée"], ["Proportion", "Proportion observée"], ["Poisson", "Moyenne observée"]]) {
    await page.getByRole("radiogroup", { name: "Paramètre testé" }).getByText(param, { exact: true }).click();
    await expect(page.getByText("Taille n", { exact: true })).toBeVisible();
    await expect(page.getByText(label, { exact: true })).toBeVisible();
    await expectNoOverflow(page);
  }
  await page.getByRole("radiogroup", { name: "Paramètre testé" }).getByText("Moyenne", { exact: true }).click();
  await page.getByRole("radiogroup", { name: "Écart-type utilisé" }).getByText("De la population (σ)").click();
  await expect(page.getByText("Écart-type σ", { exact: true })).toBeVisible();
  await expectNoOverflow(page);
});

test("practice shows the data of the exercise, and a key word of the inspector renders its mathematics", async ({ page }) => {
  await example(page, "Des pots de confiture");
  await expect(explanation(page)).toContainText("Les données de l'énoncé");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await expectStatement(page);
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Explication").click();
  await explanation(page).getByText("zone de rejet", { exact: true }).first().click();
  const concept = page.getByTestId("concept-view");
  await expect(concept.locator(".katex").first()).toBeVisible();
  await expect(concept).not.toContainText("$");
});

test("the drawing names the observed statistic and the critical values", async ({ page }) => {
  await example(page, "Des pots de confiture");
  const drawing = explanation(page).getByTestId("plane");
  await expect(drawing.locator("[data-point]")).toHaveCount(3);
  await expect(drawing).toContainText("zobs");
  await expect(explanation(page)).toContainText("la zone ombrée est la zone de rejet");
});


test("the rejection drawing stays in its step, names its shaded zone and writes its critical values large enough", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 680 });
  await example(page, "Des pots de confiture");
  // The decision curve belongs to the step of the decision: it is not pinned over the earlier steps.
  await expect(page.getByTestId("pinned-slot")).toHaveCount(0);
  const figure = explanation(page).locator('[data-kind="ts.critical"]').getByTestId("plane");
  await expect(figure.getByTestId("plane-legend").locator('[data-legend="region"]')).toHaveText("Zone de rejet");
  const name = figure.locator("svg [data-point] text").first();
  await name.scrollIntoViewIfNeeded();
  expect(await name.evaluate((node) => parseFloat(getComputedStyle(node).fontSize) * (node.ownerSVGElement!.getBoundingClientRect().width / 560))).toBeGreaterThanOrEqual(11.5);
});

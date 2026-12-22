// The Khi-deux d'adéquation page: expected counts, merging, distance, decision, practice and an invalid input.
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
  await page.goto(`${ORIGIN}/#/m/stat-inferentielle/khi2-adequation`);
  await engineReady(page);
});

test("a die: the whole déroulement, a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Un dé équilibré ?");
  for (const heading of ["Ce que l'on teste", "Calculer les effectifs théoriques", "Calculer la distance du khi-deux", "Déterminer les degrés de liberté", "Décision par la p-valeur"]) {
    await expect(explanation(page)).toContainText(heading);
  }
  await expect(explanation(page)).toContainText("rien ne permet d'affirmer que la répartition n'est pas uniforme");
  await explanation(page).getByText("effectif théorique", { exact: true }).first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("Effectif théorique");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="ts.pvalue"] [data-v]').first().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("small expected counts are merged and the count of classes drops", async ({ page }) => {
  await example(page, "Des pannes par semaine");
  await expect(explanation(page)).toContainText("On regroupe");
  await expect(explanation(page)).toContainText("Après regroupement");
  await example(page, "Des couleurs de bonbons");
  await expect(explanation(page)).toContainText("on peut affirmer que la répartition ne suit pas les proportions annoncées");
});

test("proportions that do not sum to 1 are refused inline", async ({ page }) => {
  await example(page, "Des couleurs de bonbons");
  await page.getByRole("table").first().getByRole("textbox").nth(2).fill("0,9");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("pour somme exactement 1").first()).toBeVisible();
});

test("practice: the observed count given as the expected one, then right", async ({ page }) => {
  await example(page, "Un dé équilibré ?");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const expected = page.getByTestId("practice").locator('[data-question="expected"]');
  await expected.getByRole("textbox").fill("17");
  await expected.getByTestId("validate").click();
  await expect(expected.locator("[data-verdict=incorrect]")).toContainText("l'effectif observé");
  await expected.getByRole("textbox").fill("20");
  await expected.getByTestId("validate").click();
  await expect(expected.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Effectifs et distance");
});

test("observed and expected counts are one chart with a legend; no segment overflows; the curve's numbers fit", async ({ page }) => {
  await example(page, "Un dé équilibré ?");
  await expect(explanation(page).locator('[data-chart="bars"]')).toHaveCount(1);
  await expect(explanation(page).locator('[data-chart="bars"]')).toContainText("Effectifs théoriques");
  const overflowing = await page.getByRole("radiogroup", { name: "Loi à tester" }).evaluate((group) => [...group.querySelectorAll("button, label")].filter((el) => el.scrollWidth > el.clientWidth).length);
  expect(overflowing).toBe(0);
  const clipped = await page.locator("svg", { has: page.locator("text") }).evaluateAll((svgs) =>
    svgs.flatMap((svg) => [...svg.querySelectorAll("text")].filter((text) => text.getBoundingClientRect().left < svg.getBoundingClientRect().left - 0.5).map((text) => text.textContent)));
  expect(clipped).toEqual([]);
});

test("nothing typed yet: the page says what to type", async ({ page }) => {
  await page.keyboard.press("Control+Enter");
  await page.getByRole("button", { name: "Tester l'adéquation" }).click();
  await expect(page.getByText("Saisissez au moins deux modalités").first()).toBeVisible();
});

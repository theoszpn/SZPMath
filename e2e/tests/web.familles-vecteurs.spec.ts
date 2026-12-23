// The families-of-vectors page: every task reaches its conclusion, the elimination can be opened, values can be inspected, practice.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");
const explanation = (page: Page) => page.getByTestId("explanation");
const section = (page: Page, kind: string) => explanation(page).locator(`section[data-kind="${kind}"]`);

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/familles-vecteurs`);
  await engineReady(page);
});

test("typed vectors are studied from the keyboard", async ({ page }) => {
  const grid = page.getByRole("group", { name: "Vecteurs (un vecteur par colonne)" });
  await expect(grid.getByRole("textbox")).toHaveCount(9);
  // u1 = (1, 0, 0), u2 = (0, 1, 0), u3 = (1, 1, 0): the third is the sum of the first two.
  const entries = ["1", "", "1", "", "1", "1", "", "", ""];
  for (const [i, value] of entries.entries()) await grid.getByRole("textbox").nth(i).fill(value);
  await page.keyboard.press("Control+Enter");
  await expect(explanation(page)).toContainText("La famille est liée.");
  await expect(section(page, "familles.relation")).toHaveCount(1);
});

test("the vector w appears only for the combination task, with one entry per coordinate", async ({ page }) => {
  await expect(page.getByRole("group", { name: "Vecteur w" })).toHaveCount(0);
  await page.getByLabel("Question posée", { exact: true }).selectOption("combinaison");
  await expect(page.getByRole("group", { name: "Vecteur w" }).getByRole("textbox")).toHaveCount(3);
});

test("each task reaches its conclusion", async ({ page }) => {
  await example(page, "Trois vecteurs libres");
  await expect(explanation(page)).toContainText("La famille est libre.");
  await expect(section(page, "familles.libre")).toHaveCount(1);
  await expect(section(page, "familles.relation")).toHaveCount(0);

  await example(page, "Une famille liée");
  await expect(explanation(page)).toContainText("La famille est liée.");
  await expect(section(page, "familles.relation")).toHaveCount(1);

  await example(page, "Génératrice ou non ?");
  await expect(explanation(page)).toContainText("La famille n'est pas génératrice");
  await expect(section(page, "familles.generatrice")).toHaveCount(1);

  await example(page, "Une base avec trop de vecteurs");
  await expect(explanation(page)).toContainText("ne peut pas être une base de");
  await expect(section(page, "familles.count")).toHaveCount(1);
  await expect(section(page, "familles.solve")).toHaveCount(0);

  await example(page, "Rang de quatre vecteurs");
  await expect(explanation(page)).toContainText("Le rang de la famille est 2.");
  await expect(section(page, "familles.rank")).toHaveCount(1);

  await example(page, "Combinaison linéaire");
  await expect(explanation(page)).toContainText("est une combinaison linéaire de la famille");
  await expect(section(page, "familles.combination")).toHaveCount(1);
});

test("the shortcut for more vectors than the dimension comes before the system", async ({ page }) => {
  const grid = page.getByRole("group", { name: "Vecteurs (un vecteur par colonne)" });
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name: "Rang de quatre vecteurs", exact: true }).click();
  await expect(grid.getByRole("textbox")).toHaveCount(12);
  await page.getByLabel("Question posée", { exact: true }).selectOption("libre");
  await page.getByTestId("solve").click();
  await expect(section(page, "familles.shortcut")).toContainText("plus que la dimension");
  await expect(section(page, "familles.solve")).toHaveCount(1);
});

test("the Gauss elimination is folded in the resolution step and can be opened", async ({ page }) => {
  await example(page, "Une famille liée");
  const first = section(page, "familles.solve").locator('details[data-kind="gauss.elimination"]').first();
  await expect(first).toBeAttached();
  await expect(first).not.toHaveAttribute("open", "");
  await first.locator("summary").click();
  await expect(first).toHaveAttribute("open", "");
});

test("a value of the relation can be inspected", async ({ page }) => {
  await example(page, "Une famille liée");
  await section(page, "familles.relation").locator("[data-v]").first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
});

test("practice: the rank, the system, then the conclusion, with the typical mistakes", async ({ page }) => {
  await example(page, "Une famille liée");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");

  const rank = practice.locator('[data-question="rank"]');
  await rank.getByRole("textbox").fill("3");
  await rank.getByTestId("validate").click();
  await expect(rank.locator("[data-verdict=incorrect]")).toContainText("nombre de vecteurs");
  await rank.getByRole("textbox").fill("2");
  await rank.getByTestId("validate").click();
  await expect(rank.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const nature = practice.locator('[data-question="nature"]');
  await nature.locator('[data-option="zero"]').click();
  await nature.getByTestId("validate").click();
  await expect(nature.locator("[data-verdict=incorrect]")).toContainText("d'autres solutions que la solution nulle");
  await nature.locator('[data-option="infinite"]').click();
  await nature.getByTestId("validate").click();
  await expect(nature.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const conclusion = practice.locator('[data-question="conclusion"]');
  await conclusion.locator('[data-option="libre"]').click();
  await conclusion.getByTestId("validate").click();
  await expect(conclusion.locator("[data-verdict=incorrect]")).toContainText("ne suffit pas");
  await conclusion.locator('[data-option="liee"]').click();
  await conclusion.getByTestId("validate").click();
  await expect(conclusion.locator("[data-verdict=correct]")).toBeVisible();
  await practice.getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("practice-done")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Compter les vecteurs");
});

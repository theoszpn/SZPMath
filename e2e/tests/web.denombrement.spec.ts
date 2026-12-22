// The Dénombrement page: factorial, combinations, arrangements, the guide, practice.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";
import { expectNamed, expectNoSpill, expectStatement } from "./probabilites";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const explanation = (page: Page) => page.getByTestId("explanation");

async function example(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name, exact: true }).click();
  await expect(explanation(page)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/probabilites/denombrement`);
  await engineReady(page);
});

test("combinations are explained with the cancellation, and a key word and a value open the inspector", async ({ page }) => {
  await example(page, "Un comité");
  await expect(explanation(page)).toContainText("Le nombre de combinaisons");
  await expect(explanation(page)).toContainText("On simplifie");
  await expect(explanation(page)).toContainText("loi binomiale");
  await explanation(page).getByText("combinaison", { exact: true }).first().click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector).toContainText("ordre");
  await page.keyboard.press("Escape");
  await explanation(page).locator('[data-kind="dn.combination"] [data-v]').last().click();
  await expect(inspector.getByTestId("value-view")).toContainText("Calcul");
});

test("the guide and the arrangements are labelled out of the course", async ({ page }) => {
  await example(page, "Un podium");
  await expect(explanation(page)).toContainText("Hors programme");
  await expect(explanation(page)).toContainText("Quelle formule choisir");
  await expect(explanation(page)).toContainText("Le nombre d'arrangements");
});

test("choosing more objects than there are is explained, not refused", async ({ page }) => {
  await example(page, "Trop d'objets à choisir");
  await expect(explanation(page)).toContainText("aucun choix possible");
  await expect(explanation(page).locator('[data-kind="dn.combination"]')).toHaveCount(0);
});

test("a number that is too big is refused inline", async ({ page }) => {
  await example(page, "Un comité");
  await page.getByRole("textbox", { name: "n (nombre d'objets)" }).fill("61");
  await page.keyboard.press("Control+Enter");
  await expect(page.getByText("trop grand").first()).toBeVisible();
});

test("practice: a wrong then a right value", async ({ page }) => {
  await example(page, "Un comité");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const value = page.getByTestId("practice").locator('[data-question="value"]');
  await value.getByRole("textbox").fill("336");
  await value.getByTestId("validate").click();
  await expect(value.locator("[data-verdict=incorrect]")).toContainText("compté avec l'ordre");
  await value.getByRole("textbox").fill("56");
  await value.getByTestId("validate").click();
  await expect(value.locator("[data-verdict=correct]")).toBeVisible();
});

test("a new exercise and the formula sheet", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await page.getByRole("button", { name: "Formulaire" }).click();
  await expect(page.getByTestId("formula-sheet")).toContainText("Combinaisons");
});

test("the four tasks are all readable, the fields are named on screen, and the conclusion says what was counted", async ({ page }) => {
  await example(page, "Un comité");
  await expectNoSpill(page);
  await expectNamed(page, "n (nombre d'objets)");
  await expectNamed(page, "k (nombre d'objets choisis)");
  await expect(explanation(page).getByText("façons de choisir")).toContainText("parmi");
});

test("a worded situation is part of the statement of a practice exercise", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByText("Plus difficile").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await expectStatement(page);
});

test("a generated situation does not show the formula choices in the form", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.getByText("Plus difficile").click();
  await page.getByTestId("new-exercise").click();
  await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();
  await expect(page.getByText("Les données de l'exercice sont dans l'énoncé")).toBeVisible();
  await expect(page.getByText("Que voulez-vous compter ?")).toHaveCount(0);
  await expect(page.getByText("Un même objet peut-il être choisi plusieurs fois ?")).toHaveCount(0);
  await expect(page.getByText("L'ordre des objets choisis compte-t-il ?")).toHaveCount(0);
});

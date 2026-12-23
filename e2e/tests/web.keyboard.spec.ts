// Every value that can be clicked can also be reached and opened from the keyboard (SPEC §9.7):
// one Tab stop per formula and per matrix, the arrows move inside.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const explanation = (page: Page) => page.getByTestId("explanation");

async function solved(page: Page, route: string): Promise<void> {
  await page.goto(`${ORIGIN}/#/${route}`);
  await engineReady(page);
  await page.getByRole("button", { name: "Exemples", exact: true }).click();
  await page.getByRole("dialog", { name: "Exemples" }).getByRole("button").first().click();
  await expect(explanation(page)).toBeVisible();
}

test("a matrix is one Tab stop: the arrows move in it, Entrée opens the value, Échap comes back", async ({ page }) => {
  await solved(page, "m/algebre/pivot-gauss");
  const grid = explanation(page).getByRole("grid").first();
  await expect(grid).toHaveAccessibleName(/Entrée pour voir/);
  await expect(grid.locator('[role=gridcell][tabindex="0"]')).toHaveCount(1);
  const cells = grid.getByRole("gridcell");
  await cells.first().focus();
  await page.keyboard.press("ArrowRight");
  await page.keyboard.press("ArrowDown");
  await expect(grid.locator('[data-at="1,1"]')).toBeFocused();
  await page.keyboard.press("Enter");
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await expect(inspector).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(grid.locator('[data-at="1,1"]')).toBeFocused();
});

test("the values written in a formula have keyboard buttons, one Tab stop per formula", async ({ page }) => {
  await solved(page, "m/algebre/pivot-gauss");
  const group = explanation(page).getByRole("group", { name: /Valeurs à inspecter dans cette formule/ }).filter({ has: page.locator("button + button") }).first();
  await expect(group.locator('button[tabindex="0"]')).toHaveCount(1);
  await group.locator("button").first().focus();
  await expect(explanation(page).locator("[data-kbd]")).toHaveCount(1);
  await page.keyboard.press("ArrowRight");
  await expect(group.locator("button").nth(1)).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("complementary", { name: "Inspecteur" }).getByTestId("value-view")).toBeVisible();
});

test("a value in the title of a folded step is opened from the keyboard without unfolding it", async ({ page }) => {
  await solved(page, "m/algebre/inverse");
  const group = explanation(page).getByRole("group", { name: /dans le titre/ }).first();
  await group.locator("button").first().focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("complementary", { name: "Inspecteur" })).toBeVisible();
  await expect(explanation(page).locator("summary button, summary [role=button]")).toHaveCount(0);
});

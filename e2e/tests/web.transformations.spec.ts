// The Transformations page: a `visual` page. The drawing follows the matrix; the engine
// provides what is read in it.
import { expect, test } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/transformations`);
  await engineReady(page);
  await expect(page.getByTestId("scene")).toBeVisible();
});

test("the drawing and the reading follow the matrix as it is typed", async ({ page }) => {
  const scene = page.getByTestId("scene");
  await expect(scene).toHaveAttribute("data-dimension", "2");
  await expect(page.getByTestId("explanation")).toContainText("toutes les aires sont multipliées par");
  const matrix = page.getByRole("grid", { name: "Matrice A" });
  await matrix.getByRole("textbox").nth(0).fill("2");
  await matrix.getByRole("textbox").nth(1).fill("0");
  await matrix.getByRole("textbox").nth(3).fill("3");
  await expect(page.getByTestId("explanation")).toContainText("multipliées par 6");
  // A letter is refused, and the last valid drawing stays.
  await matrix.getByRole("textbox").nth(0).fill("a");
  await expect(page.getByRole("alert")).toContainText("chaque coefficient doit être un nombre");
  await expect(scene).toBeVisible();
});

test("examples: a flattening map, kept directions, and none for a rotation", async ({ page }) => {
  await page.getByRole("button", { name: "Projection (déterminant nul)", exact: true }).click();
  await expect(page.getByTestId("explanation")).toContainText("écrasé");
  await page.getByRole("button", { name: "Deux directions conservées", exact: true }).click();
  await expect(page.locator('[data-testid="scene"] [data-tone="direction"]')).toHaveCount(2);
  await page.getByRole("switch", { name: "Directions conservées" }).click();
  await expect(page.locator('[data-testid="scene"] [data-tone="direction"]')).toHaveCount(0);
  await page.getByRole("button", { name: "Rotation d'un quart de tour", exact: true }).click();
  await expect(page.getByTestId("explanation")).toContainText("aucune direction n'est conservée");
});

test("the animation goes from the identity to the matrix", async ({ page }) => {
  const progress = page.getByLabel("Avancement de la transformation");
  await progress.fill("0");
  // With the shear shown at the start, the image of the second basis vector is the one that moves.
  const arrow = page.locator('[data-testid="scene"] [data-tone="after"] text').last();
  const before = await arrow.getAttribute("x");
  await page.getByTestId("animate").click();
  await expect(progress).toHaveValue("1");
  expect(await arrow.getAttribute("x")).not.toBe(before);
});

test("in space the view turns, and the columns combine", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Espace" }).getByText("Espace (3D)").click();
  const scene = page.getByTestId("scene");
  await expect(scene).toHaveAttribute("data-dimension", "3");
  await page.getByRole("button", { name: "Cisaillement dans l'espace", exact: true }).click();
  await expect(page.getByTestId("explanation")).toContainText("tous les volumes sont multipliés par");
  // Choosing an example plays the animation: positions are read once it has finished.
  await expect(page.getByTestId("animate")).not.toHaveAttribute("data-playing");
  await expect(page.getByLabel("Avancement de la transformation")).toHaveValue("1");
  const line = scene.locator('[data-tone="after"] line').first();
  const before = await line.getAttribute("x2");
  const box = (await scene.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 120, box.y + box.height / 2 + 30, { steps: 5 });
  await page.mouse.up();
  await expect.poll(() => line.getAttribute("x2")).not.toBe(before);
  await page.getByRole("button", { name: "Vue initiale" }).click();
  await expect.poll(() => line.getAttribute("x2")).toBe(before);

  await page.getByRole("switch", { name: "Combinaison linéaire des colonnes" }).click();
  // Columns (1,0,0), (1,1,0), (0,1,1) with coefficients 1, 1, 1.
  await expect(page.getByTestId("combination")).toContainText("(2 ; 2 ; 1)");
  await expect(scene.locator('[data-tone="result"]')).toHaveCount(1);
});

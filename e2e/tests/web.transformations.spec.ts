// The Transformations page: a `visual` page. The drawing follows the matrix; the engine
// provides what is read in it.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");

/** How many times the animation has started by itself. */
const autoplays = async (page: Page) => Number(await page.getByTestId("visual").getAttribute("data-autoplays"));
/** Waits for the animation started by a new matrix to reach its end. */
async function played(page: Page, count: number) {
  await expect(page.getByTestId("visual")).toHaveAttribute("data-autoplays", String(count));
  await expect(page.getByTestId("animate")).not.toHaveAttribute("data-playing");
  await expect(page.getByLabel("Avancement de la transformation")).toHaveValue("1");
}
const cells = (page: Page) => page.getByRole("group", { name: "Matrice A" }).getByRole("textbox");
const values = (page: Page) => cells(page).evaluateAll((inputs) => inputs.map((input) => (input as HTMLInputElement).value));

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/transformations`);
  await engineReady(page);
  await expect(page.getByTestId("scene")).toBeVisible();
  // The first drawing plays its animation once.
  await played(page, 1);
});

test("the drawing and the reading follow the matrix as it is typed", async ({ page }) => {
  const scene = page.getByTestId("scene");
  await expect(scene).toHaveAttribute("data-dimension", "2");
  await expect(page.getByTestId("explanation")).toContainText("toutes les aires sont multipliées par");
  await cells(page).nth(0).fill("2");
  await cells(page).nth(1).fill("0");
  await cells(page).nth(3).fill("3");
  await expect(page.getByTestId("explanation")).toContainText("multipliées par 6");
  // The area is written inside the image of the unit square once the animation has ended.
  await expect(page.getByTestId("animate")).not.toHaveAttribute("data-playing");
  await expect(page.getByTestId("scene-label")).toContainText("aire");
  await expect(page.getByTestId("scene-label")).toContainText("6");
  await expect(page.getByTestId("scene-label")).not.toHaveAttribute("data-hidden");
  // A letter is refused, and the last valid drawing stays.
  await cells(page).nth(0).fill("a");
  await expect(page.getByRole("alert")).toContainText("chaque coefficient doit être un nombre");
  await expect(scene).toBeVisible();
});

test("each basis vector has one colour, on the drawing and on its column of the matrix", async ({ page }) => {
  const scene = page.getByTestId("scene");
  // The image of each basis vector, its handle, its column in the form and in the explanation.
  for (const [column, tone] of [[0, "basis-1"], [1, "basis-2"]] as const) {
    await expect(scene.locator(`g[data-tone="${tone}"]`)).toHaveCount(1);
    await expect(scene.locator(`[data-handle="${column}"]`)).toHaveClass(new RegExp(`tone-${tone}`));
    await expect(cells(page).nth(column)).toHaveAttribute("data-tone", tone);
    await expect(cells(page).nth(column + 2)).toHaveAttribute("data-tone", tone);
    await expect(page.getByTestId("explanation").locator(`[role="gridcell"][data-tone="${tone}"]`).first()).toBeVisible();
  }
  // Both grids are drawn: the one of the start under the transformed one.
  expect(await scene.locator('[data-grid="before"]').count()).toBeGreaterThan(4);
  expect(await scene.locator('[data-grid="after"]').count()).toBeGreaterThan(4);
  await page.getByRole("switch", { name: "Quadrillage" }).click();
  await expect(scene.locator("[data-grid]")).toHaveCount(0);
});

test("examples: a flattening map, kept directions, a flipped square, and no direction for a rotation", async ({ page }) => {
  await page.getByRole("button", { name: "Écrasement sur une droite", exact: true }).click();
  await expect(page.getByTestId("explanation")).toContainText("écrasé");
  await page.getByRole("button", { name: "Deux directions conservées", exact: true }).click();
  await expect(page.locator('[data-testid="scene"] [data-tone="direction"]')).toHaveCount(2);
  await page.getByRole("switch", { name: "Directions conservées" }).click();
  await expect(page.locator('[data-testid="scene"] [data-tone="direction"]')).toHaveCount(0);
  // A symmetry reverses orientation: the square is hatched and the drawing says so.
  await page.getByRole("button", { name: "Symétrie", exact: true }).click();
  await expect(page.getByTestId("flipped")).toHaveText("orientation inversée");
  await expect(page.locator('[data-testid="scene"] [data-face="flipped"]')).toHaveCount(1);
  await page.getByRole("button", { name: "Rotation d'un quart de tour", exact: true }).click();
  await expect(page.getByTestId("explanation")).toContainText("aucune direction n'est conservée");
  await expect(page.getByTestId("flipped")).toHaveCount(0);
  await expect(page.locator('[data-testid="scene"] [data-face="area"]')).toHaveCount(1);
});

test("a new matrix plays the animation by itself; it can be paused, moved and played again", async ({ page }) => {
  const progress = page.getByLabel("Avancement de la transformation");
  const animate = page.getByTestId("animate");
  await page.getByRole("button", { name: "Étirement", exact: true }).click();
  await expect(page.getByTestId("visual")).toHaveAttribute("data-autoplays", "2");
  await expect(animate).toHaveAttribute("data-playing", "true");
  await expect(animate).toHaveText("Pause");
  await animate.click();
  await expect(animate).not.toHaveAttribute("data-playing");
  expect(Number(await progress.inputValue())).toBeLessThan(1);
  await expect(animate).toHaveText("Lire");
  // From the identity, the image of the first basis vector is the one this map moves.
  await progress.fill("0");
  const arrow = page.locator('[data-testid="scene"] g[data-tone="basis-1"] line');
  const before = await arrow.getAttribute("x2");
  await animate.click();
  await expect(progress).toHaveValue("1");
  await expect(animate).toHaveText("Rejouer");
  expect(await arrow.getAttribute("x2")).not.toBe(before);
  // Typing a coefficient plays it again.
  await cells(page).nth(0).fill("3");
  await played(page, 3);
});

test("with reduced motion the drawing goes straight to the transformed plane", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.getByRole("button", { name: "Étirement", exact: true }).click();
  await expect(page.getByTestId("visual")).toHaveAttribute("data-autoplays", "2");
  await expect(page.getByTestId("animate")).not.toHaveAttribute("data-playing");
  await expect(page.getByLabel("Avancement de la transformation")).toHaveValue("1");
});

test("dragging the tip of a vector, or moving it with the arrow keys, changes the matrix", async ({ page }) => {
  // The shear shown at the start: f(e1) = (1, 0), f(e2) = (1, 1).
  expect(await values(page)).toEqual(["1", "1", "0", "1"]);
  const first = page.locator('[data-handle="0"]');
  const second = page.locator('[data-handle="1"]');
  await expect(first).toHaveAttribute("aria-valuetext", "(1 ; 0)");
  const from = (await first.boundingBox())!;
  const to = (await second.boundingBox())!;
  await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
  await page.mouse.down();
  await page.mouse.move(to.x + to.width / 2, to.y + to.height / 2, { steps: 8 });
  await page.mouse.up();
  // The first column is now (1, 1): the square is flattened, and the explanation says so.
  expect(await values(page)).toEqual(["1", "1", "1", "1"]);
  await expect(page.getByTestId("explanation")).toContainText("écrasé");
  // Arrow keys move a vector by halves.
  await second.focus();
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("ArrowLeft");
  expect(await values(page)).toEqual(["1", "1/2", "1", "2"]);
  await expect(second).toHaveAttribute("aria-valuetext", "(0,5 ; 2)");
  await expect(page.getByTestId("explanation")).toContainText("toutes les aires sont multipliées par");
  await expect(page.getByTestId("scene-label")).not.toHaveAttribute("data-hidden");
  // A matrix set by hand is drawn at once: the animation is not played again.
  expect(await autoplays(page)).toBe(1);
});

test("in space the view turns, and the columns combine", async ({ page }) => {
  await page.getByRole("radiogroup", { name: "Espace" }).getByText("Espace (3D)").click();
  const scene = page.getByTestId("scene");
  await expect(scene).toHaveAttribute("data-dimension", "3");
  await played(page, 2);
  await expect(cells(page).nth(2)).toHaveAttribute("data-tone", "basis-3");
  await page.getByRole("button", { name: "Cisaillement dans l'espace", exact: true }).click();
  // Choosing an example plays the animation: positions are read once it has finished.
  await played(page, 3);
  await expect(page.getByTestId("explanation")).toContainText("tous les volumes sont multipliés par");
  await expect(page.getByTestId("scene-corner")).toContainText("volume");
  await expect(scene.locator('[data-face="area"]')).toHaveCount(6);
  const line = scene.locator('g[data-tone="basis-2"] line');
  const before = await line.getAttribute("x2");
  const box = (await scene.boundingBox())!;
  await page.mouse.move(box.x + box.width / 4, box.y + box.height / 4);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 4 + 120, box.y + box.height / 4 + 30, { steps: 5 });
  await page.mouse.up();
  await expect.poll(() => line.getAttribute("x2")).not.toBe(before);
  await page.getByRole("button", { name: "Vue initiale" }).click();
  await expect.poll(() => line.getAttribute("x2")).toBe(before);

  await page.getByRole("switch", { name: "Combinaison linéaire des colonnes" }).click();
  // Columns (1,0,0), (1,1,0), (0,1,1) with coefficients 1, 1, 1.
  await expect(page.getByTestId("combination")).toContainText("(2 ; 2 ; 1)");
  await expect(scene.locator('[data-tone="result"]')).toHaveCount(1);
});

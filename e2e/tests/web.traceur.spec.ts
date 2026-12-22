// Traceur de courbes: several curves, readout, zoom and pan, features in the inspector.
import { expect, test, type Page } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
const plane = (page: Page) => page.getByTestId("plane");
const drawing = (page: Page) => plane(page).locator("svg[data-window]");

test.beforeEach(async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/analyse/traceur`);
  await engineReady(page);
  await page.getByRole("button", { name: "Parabole et droite", exact: true }).click();
  await expect(drawing(page)).toBeVisible();
});

test("two curves, their points, the inspector and a key word", async ({ page }) => {
  await expect(plane(page).getByTestId("curve").first()).toBeVisible();
  await expect(page.getByTestId("explanation")).toContainText("Intersections");
  await plane(page).locator('[data-point="I_1"]').click();
  const inspector = page.getByRole("complementary", { name: "Inspecteur" });
  await expect(inspector.getByTestId("value-view")).toBeVisible();
  await page.getByTestId("explanation").locator('[data-concept="racine"]').first().click();
  await expect(inspector).toContainText("Racine");
});

test("readout, zoom, pan and back to the starting window", async ({ page }) => {
  const box = (await drawing(page).boundingBox())!;
  await page.mouse.move(box.x + box.width * 0.7, box.y + box.height * 0.3);
  await expect(page.getByTestId("plane-readout")).toContainText("≈");
  const start = await drawing(page).getAttribute("data-window");
  await plane(page).getByRole("button", { name: "Zoomer", exact: true }).click();
  await expect(drawing(page)).not.toHaveAttribute("data-window", start!);
  const zoomed = await drawing(page).getAttribute("data-window");
  await page.mouse.move(box.x + box.width * 0.3, box.y + box.height * 0.2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.6, box.y + box.height * 0.2, { steps: 5 });
  await page.mouse.up();
  await expect(drawing(page)).not.toHaveAttribute("data-window", zoomed!);
  await plane(page).getByRole("button", { name: "Fenêtre de départ" }).click();
  await expect(drawing(page)).toHaveAttribute("data-window", start!);
});

test("an invalid input is reported and the last drawing stays", async ({ page }) => {
  await page.getByRole("textbox", { name: "Fonction 1" }).fill("x + y");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(drawing(page)).toBeVisible();
});

test("a trackpad swipe zooms gently, a sideways one moves, and the drawing stays pinned", async ({ page }) => {
  const span = async () => {
    const [x0, x1] = (await drawing(page).getAttribute("data-window"))!.split(" ").map(Number);
    return { from: x0!, width: x1! - x0! };
  };
  const swipe = (deltaX: number, deltaY: number) =>
    drawing(page).evaluate(
      (svg, delta) => {
        const box = svg.getBoundingClientRect();
        for (let i = 0; i < 30; i++) svg.dispatchEvent(new WheelEvent("wheel", { ...delta, clientX: box.x + box.width / 2, clientY: box.y + box.height / 2, bubbles: true, cancelable: true }));
      },
      { deltaX, deltaY },
    );
  const start = await span();
  await swipe(0, -4);
  await expect.poll(async () => (await span()).width).toBeLessThan(start.width);
  expect((await span()).width).toBeGreaterThan(start.width * 0.7);
  const zoomed = await span();
  await swipe(4, 0);
  await expect.poll(async () => (await span()).from).toBeGreaterThan(zoomed.from);
  expect((await span()).width).toBeCloseTo(zoomed.width, 1);
  await page.getByTestId("explanation").locator("[data-step]").last().scrollIntoViewIfNeeded();
  await expect(plane(page)).toBeInViewport();
});

test("the four bounds of the window are labelled on screen", async ({ page }) => {
  for (const label of ["x minimum", "x maximum", "y minimum", "y maximum"]) await expect(page.getByText(label, { exact: true })).toBeVisible();
});

test("punctuation after a key word never wraps alone", async ({ page }) => {
  const lonely = await page.getByTestId("explanation").locator("p").evaluateAll((paragraphs) =>
    paragraphs.filter((p) => [...p.querySelectorAll("[data-concept]")].some((c) => c.nextSibling?.textContent?.match(/^[.,;:]/) && c.getBoundingClientRect().right - p.getBoundingClientRect().left > 0 && c.nextSibling.nodeType === 3 && (() => {
      const range = document.createRange();
      range.setStart(c.nextSibling!, 0);
      range.setEnd(c.nextSibling!, 1);
      return range.getBoundingClientRect().top > c.getBoundingClientRect().bottom - 2;
    })())).length,
  );
  expect(lonely).toBe(0);
});

// Scenarios shared by the desktop and web tests.
import { expect, type Page } from "@playwright/test";

/** Waits for the engine and returns its start-up time in milliseconds. */
export async function engineReady(page: Page): Promise<number> {
  const html = page.locator("html");
  // A failed start is reported at once with its cause, instead of a 90 s wait for a state that cannot come.
  await expect(html).toHaveAttribute("data-engine", /^(ready|failed)$/, { timeout: 90_000 });
  if ((await html.getAttribute("data-engine")) === "failed") {
    throw new Error(`the engine failed to start: ${(await html.getAttribute("data-engine-detail")) ?? "no detail"}`);
  }
  return Number(await page.locator("html").getAttribute("data-engine-ready-ms"));
}

/** Types an expression in the gallery and checks the engine renders it: a full round trip through the worker. */
export async function previewRoundTrip(page: Page): Promise<void> {
  await page.evaluate(() => { location.hash = "#/galerie"; });
  const field = page.getByLabel("Fonction", { exact: true });
  await field.fill("ln(x) + 1,5");
  const preview = page.locator('[aria-live="polite"]', { has: page.locator(".katex") }).first();
  await expect(preview).toContainText("ln");
  await field.fill("foo(x)");
  await expect(page.getByText("« foo » n'est pas reconnu.")).toBeVisible();
}

/** Opens the Gauss page, solves a built-in example and returns how long the solve took, in milliseconds. */
export async function solveGaussExample(page: Page): Promise<number> {
  await page.evaluate(() => { location.hash = "#/m/algebre/pivot-gauss"; });
  await page.getByRole("button", { name: "Exemples" }).click();
  const started = Date.now();
  await page.getByRole("button", { name: "Une unique solution", exact: true }).click();
  await expect(page.getByTestId("explanation")).toBeVisible();
  await expect(page.locator("[data-step]")).toHaveCount(7);
  return Date.now() - started;
}

/** A profile that opens the app for the first time is offered the guided tour (SPEC §8.12): decline it. */
export async function declineTour(page: Page): Promise<void> {
  const seen = await page.evaluate(() => (JSON.parse(localStorage.getItem("szpmath") ?? "{}") as { state?: { tourSeen?: boolean } }).state?.tourSeen === true);
  if (!seen) await page.getByRole("alertdialog").getByRole("button", { name: "Passer", exact: true }).click();
}

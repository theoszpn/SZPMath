// The milestone 1 scenario, shared by the desktop and web tests.
import { expect, type Page } from "@playwright/test";

export interface Measurements {
  readyMs: number;
  solveMs: number;
  timings: Record<string, number>;
  versions: Record<string, string | number>;
}

export async function solveAndInspect(page: Page): Promise<Measurements> {
  const status = page.getByTestId("engine-status");
  await expect(status).toHaveAttribute("data-state", "ready", { timeout: 90_000 });
  const timings = JSON.parse((await status.getAttribute("data-timings")) ?? "{}");
  const versions = JSON.parse((await status.getAttribute("data-versions")) ?? "{}");

  await page.getByTestId("solve").click();
  const trace = page.getByTestId("trace");
  await expect(trace).toBeVisible();
  // 2x + y - z = 3, x + 3y + 2z = 1, 4x + z = 5  has the exact solution (33/25, 2/25, -7/25).
  await expect(trace.locator(".katex").first()).toBeVisible();
  await expect(trace.locator('[data-v="x1"]')).toContainText("33");
  await expect(trace.locator('[data-v="x1"]')).toContainText("25");
  await expect(trace.locator('[data-block="result"]')).toContainText("unique solution");

  // Second solve is the warm measurement.
  await page.getByTestId("solve").click();
  await expect(trace).toHaveAttribute("data-solve-ms", /\d+/);
  const solveMs = Number(await trace.getAttribute("data-solve-ms"));

  await trace.locator('[data-v="x1"]').click();
  await expect(page.getByTestId("provenance")).toHaveAttribute("data-produced-by", "s2");

  return { readyMs: timings.readyMs, solveMs, timings, versions };
}

// The same build, served statically, works in Chromium and WebKit with every request
// outside its own origin refused.
import { expect, test } from "@playwright/test";
import { engineReady, previewRoundTrip } from "./flow";

const ORIGIN = (process.env.SZP_ORIGIN ?? "http://localhost:4173");

test("web build works with no request outside its origin", async ({ page }) => {
  const external: string[] = [];
  await page.route("**/*", (route) => {
    const url = route.request().url();
    if (url.startsWith(ORIGIN) || url.startsWith("blob:") || url.startsWith("data:")) return route.continue();
    external.push(url);
    return route.abort();
  });
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));

  await page.goto(ORIGIN);
  expect(await engineReady(page)).toBeLessThanOrEqual(15_000);
  await previewRoundTrip(page);
  expect(external).toEqual([]);
  expect(errors).toEqual([]);
});

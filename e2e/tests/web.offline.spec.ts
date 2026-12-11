// Acceptance for milestone 1 (e): the same build, served statically, works in
// Chromium and WebKit with every request outside its own origin refused.
import { expect, test } from "@playwright/test";
import { mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { solveAndInspect } from "./flow";

const here = path.dirname(fileURLToPath(import.meta.url));
const ORIGIN = "http://localhost:4173";

test("web build solves with no request outside its origin", async ({ page }, testInfo) => {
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
  const measurements = await solveAndInspect(page);
  expect(external).toEqual([]);
  expect(errors).toEqual([]);

  mkdirSync(path.resolve(here, "../measurements"), { recursive: true });
  writeFileSync(
    path.resolve(here, `../measurements/m1-${testInfo.project.name}.json`),
    JSON.stringify(measurements, null, 2),
  );
});

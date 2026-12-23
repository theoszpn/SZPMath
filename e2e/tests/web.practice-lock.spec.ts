// What practice counts (SPEC §8.3): the same answer given again is not a second attempt, and a
// question whose correction is on screen is over.
import { expect, test } from "@playwright/test";
import { engineReady } from "./flow";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";

test("the same wrong answer is counted once, and a corrected question is locked", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/determinant`);
  await engineReady(page);
  await page.getByRole("button", { name: "Exemples" }).click();
  await page.getByRole("button", { name: "Ordre 3, une colonne presque vide", exact: true }).click();
  await expect(page.getByTestId("explanation")).toBeVisible();
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  const practice = page.getByTestId("practice");
  const line = practice.locator('[data-question="line"]');
  await line.locator('[data-option="row:0"]').click();
  await line.getByTestId("validate").click();
  await practice.getByRole("button", { name: "Suivant" }).click();

  const cofactors = practice.locator('[data-question="cofactors"]');
  const field = cofactors.getByRole("textbox");
  await field.fill("-7");
  await cofactors.getByTestId("validate").click();
  await expect(cofactors.locator("[data-verdict=incorrect]")).toBeVisible();
  await field.fill(" -7 ");
  await cofactors.getByTestId("validate").click();
  await expect(cofactors.locator("[data-verdict=incorrect]")).toBeVisible();

  await cofactors.getByRole("button", { name: "Voir la correction" }).click();
  await expect(field).toBeDisabled();
  await expect(cofactors.getByTestId("validate")).toBeDisabled();
  await expect(cofactors.getByRole("button", { name: "Voir la correction" })).toHaveCount(0);

  // The line (right) and the cofactors (wrong, once): two answers, one of them right.
  await page.goto(`${ORIGIN}/#/statistiques`);
  const row = page.getByTestId("statistics-table").getByRole("row", { name: /Déterminant/ });
  await expect(row.getByRole("cell").nth(1)).toHaveText("2");
  await expect(row).toContainText("50 %");
});

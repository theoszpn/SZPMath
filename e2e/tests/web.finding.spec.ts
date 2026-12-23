// Finding a page without knowing its name (SPEC §8.8, §9.1): each page says what it does, the
// search answers verbs, and a module lists its pages.
import { expect, test } from "@playwright/test";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";

test("the search answers what a student wants to do", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/`);
  const box = page.getByRole("combobox", { name: "Rechercher" });
  const first = page.getByTestId("search-group-page").getByRole("option").first();
  for (const [query, title, sentence] of [
    ["résoudre", "Pivot de Gauss", "Résout un système linéaire"],
    ["inverser une matrice", "Inverse", "Inverse une matrice carrée"],
    ["dériver", "Dérivation", "Dérive une fonction"],
    ["calculer l'inverse", "Inverse", "Inverse une matrice carrée"],
  ] as const) {
    await box.fill(query);
    await expect(first).toContainText(title);
    await expect(first).toContainText(sentence);
  }
});

test("a page says what it does, and its module lists every page", async ({ page }) => {
  await page.goto(`${ORIGIN}/#/m/algebre/familles-vecteurs`);
  await expect(page.getByTestId("page-purpose")).toContainText("libres, liés");
  await page.getByRole("button", { name: "Toutes les pages : Algèbre linéaire" }).click();
  const overview = page.getByTestId("module-overview");
  await expect(overview.getByRole("link")).toHaveCount(10);
  await overview.getByRole("link", { name: /Pivot de Gauss/ }).click();
  await expect(page.getByTestId("page-purpose")).toContainText("Résout un système linéaire");
});

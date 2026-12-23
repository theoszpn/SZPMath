// First exploration: the shell screens and the overlays of a solver page, as text (ARIA) and pictures.
import { open, go, shot, aria, example } from "./lib.mjs";

const { browser, page } = await open();
const section = (t) => console.log(`\n===== ${t} =====`);

section("HOME main");
await aria(page, "main");

section("SEARCH: 'systeme'");
await page.keyboard.press("Control+k");
await page.keyboard.type("systeme");
await page.waitForTimeout(500);
await shot(page, "search-systeme");
await aria(page, "nav, aside");
await page.keyboard.press("Escape");

section("SEARCH: 'équation' / 'resoudre' / 'ecart type' / 'xyzzy'");
for (const q of ["équation", "resoudre", "ecart type", "moyenne", "xyzzy", "p-valeur", "gauss"]) {
  await page.getByRole("combobox", { name: "Rechercher" }).fill(q);
  await page.waitForTimeout(400);
  const box = page.getByRole("listbox");
  console.log(`-- ${q}: ` + ((await box.count()) ? (await box.first().innerText()).replace(/\n+/g, " | ").slice(0, 400) : "(no listbox) " + (await page.locator("aside, nav").first().innerText()).replace(/\n+/g, " | ").slice(0, 300)));
  if (q === "xyzzy") await shot(page, "search-none");
}
await page.keyboard.press("Escape");

section("SETTINGS");
await go(page, "reglages");
await aria(page, "main");
await shot(page, "settings");

section("GLOSSARY");
await go(page, "glossaire");
await shot(page, "glossary");
console.log((await page.locator("main").innerText()).slice(0, 1500));

section("STATISTICS empty");
await go(page, "statistiques");
await shot(page, "statistics-empty");
console.log((await page.locator("main").innerText()).slice(0, 1500));

section("PIVOT: overlays");
await go(page, "m/algebre/pivot-gauss");
await page.getByRole("button", { name: "Historique" }).first().click();
await page.waitForTimeout(300);
await shot(page, "history-empty");
console.log("history:", (await page.getByRole("dialog").first().innerText().catch(() => "no dialog")).slice(0, 300));
await page.keyboard.press("Escape");
await page.getByRole("button", { name: "Taille de la matrice" }).click();
await page.waitForTimeout(300);
await shot(page, "matrix-size");
await aria(page, "[role=dialog]");
await page.keyboard.press("Escape");
await page.getByRole("button", { name: "Exemples", exact: true }).click();
await page.waitForTimeout(300);
await shot(page, "examples-menu");
await aria(page, "[role=dialog]");
await page.keyboard.press("Escape");
await example(page, 0);
await page.getByRole("button", { name: "Exporter" }).click();
await page.waitForTimeout(300);
await shot(page, "export-menu");
await aria(page, "[role=dialog], [role=menu]");
await page.keyboard.press("Escape");
await page.getByRole("button", { name: "Formulaire" }).click();
await page.waitForTimeout(400);
await shot(page, "formula-sheet");
await page.keyboard.press("Escape");

section("PIVOT: explanation text");
console.log((await page.getByTestId("explanation").innerText()).slice(0, 2500));

section("PIVOT: errors");
await page.getByRole("button", { name: "Effacer" }).click();
await page.waitForTimeout(300);
await page.getByTestId("solve").click();
await page.waitForTimeout(800);
await shot(page, "pivot-solve-empty");
console.log("after solving empty:", (await page.locator("main").innerText()).slice(0, 600).replace(/\n+/g, " | "));
const cell = page.getByRole("textbox", { name: "Ligne 1, colonne 1" });
for (const bad of ["abc", "1 2", "1/0", "2,5", "1e3", "√2", "sqrt(2)", "2x", "--", "1/3"]) {
  await cell.fill(bad);
  await page.getByTestId("solve").click();
  await page.waitForTimeout(700);
  const alerts = await page.locator("[role=alert], [aria-invalid=true]").count();
  const msg = await page.locator("[role=alert]").allInnerTexts();
  const first = await page.getByTestId("explanation").locator(".katex").first().innerText().catch(() => "(no explanation)");
  console.log(`cell «${bad}» → alerts=${alerts} ${JSON.stringify(msg)} ; first matrix: ${first.replace(/\s+/g, " ").slice(0, 60)}`);
  if (bad === "abc") await shot(page, "pivot-error-abc");
  if (bad === "1 2") await shot(page, "pivot-space-product");
}
await browser.close();

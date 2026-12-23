// The same scenes captured on the released build and on the demo build, for the before/after pairs.
// Usage: SZP_ORIGIN=<origin> AUDIT_OUT=<dir> node docs/audit/2026-12-23/tools/demos.mjs
import { open, go, shot, example } from "./lib.mjs";

for (const theme of ["light", "dark"]) {
  const { browser, page } = await open({ theme });
  const name = (n) => `${n}.${theme}`;
  const safely = async (label, run) => { try { await run(); } catch (error) { console.log(`${label} (${theme}) FAILED: ${String(error.message).split("\n")[0]}`); } };

  await safely("d1", async () => {
    await page.mouse.click(700, 20);
    await page.keyboard.press("Tab");
    await page.waitForTimeout(500);
    await shot(page, name("d1-home-tab"));
    console.log(theme, "d1 sidebar:", await page.locator("[data-sidebar]").first().getAttribute("data-sidebar"), "| focus:", await page.evaluate(() => document.activeElement?.innerText?.slice(0, 30) ?? ""));
    if ((await page.locator("[data-sidebar]").first().getAttribute("data-sidebar")) !== "open") await page.keyboard.press("Control+b");
    await shot(page, name("d6-sidebar"), { clip: { x: 0, y: 0, width: 240, height: 140 } });
  });

  await safely("d2", async () => {
    await go(page, "m/algebre/pivot-gauss");
    await shot(page, name("d8-solve"), { clip: { x: 240, y: 440, width: 400, height: 110 } });
    const cell = page.getByRole("textbox", { name: "Ligne 1, colonne 1" });
    for (const [id, text] of [["space", "1 2"], ["zero", "1/0"], ["sqrt", "√2"]]) {
      await page.getByRole("button", { name: "Effacer" }).click();
      await cell.fill(text);
      await page.getByTestId("solve").click();
      await page.waitForTimeout(900);
      await shot(page, name(`d2-${id}`));
    }
  });

  await safely("d3", async () => {
    await go(page, "m/algebre/determinant");
    await example(page, 0);
    await shot(page, name("d3-tip"));
  });

  await safely("d5", async () => {
    await go(page, "m/algebre/pivot-gauss");
    await example(page, 0);
    await shot(page, name("d5-outline"));
    const outline = page.getByTestId("outline");
    if (await outline.count()) {
      await outline.getByRole("link").or(outline.getByRole("button")).last().click();
      await page.waitForTimeout(900);
      await shot(page, name("d5-outline-jump"));
    }
    await go(page, "m/analyse/etude-fonction");
    await example(page, 0);
    await shot(page, name("d5-outline-graph"));
  });

  await safely("d7", async () => {
    await go(page, "m/algebre/pivot-gauss");
    await example(page, 0);
    await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
    await page.waitForTimeout(900);
    const practice = page.getByTestId("practice");
    for (const box of await practice.getByRole("textbox").all()) await box.fill("1");
    await page.getByTestId("validate").first().click();
    await page.waitForTimeout(1200);
    await shot(page, name("d7-feedback"));
  });

  await safely("d6", async () => {
    await go(page, "reglages");
    await page.getByRole("combobox", { name: "Valeurs" }).selectOption({ index: 0 });
    await page.waitForTimeout(300);
    await shot(page, name("d6-settings"), { fullPage: true });
  });
  await safely("d8-wide", async () => {
    await page.setViewportSize({ width: 1920, height: 1080 });
    await go(page, "m/algebre/pivot-gauss");
    await page.reload();
    await page.getByTestId("solve").waitFor();
    await page.waitForTimeout(1500);
    await shot(page, name("d8-wide"), { clip: { x: 0, y: 60, width: 720, height: 480 } });
  });
  await browser.close();
}

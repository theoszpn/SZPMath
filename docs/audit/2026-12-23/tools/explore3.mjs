// Third exploration: keyboard on the home page, the module route, the inspector on a computed value,
// a whole practice run on the determinant page with its end screen, and dark-theme pictures.
import { open, go, shot, tallShot, example } from "./lib.mjs";
const section = (t) => console.log(`\n===== ${t} =====`);
const focusOf = (page) => page.evaluate(() => { const el = document.activeElement; if (!el || el === document.body) return "body"; const s = getComputedStyle(el); return `${el.tagName.toLowerCase()} «${(el.getAttribute("aria-label") ?? el.innerText ?? "").replace(/\s+/g, " ").slice(0, 30)}» ${s.outlineStyle !== "none" && parseFloat(s.outlineWidth) > 0 ? "ring" : s.boxShadow !== "none" ? "shadow" : "NO INDICATOR"}`; });

{
  const { browser, page } = await open({ theme: "dark" });
  section("HOME keyboard (after a click on the page background)");
  await page.mouse.click(700, 20);
  for (let i = 1; i <= 8; i++) { await page.keyboard.press("Tab"); console.log(i, await focusOf(page)); }
  await shot(page, "home-dark");
  section("MODULE route m/algebre");
  await go(page, "m/algebre");
  console.log(page.url());
  section("INSPECTOR on a computed value (dark)");
  await go(page, "m/algebre/determinant");
  await example(page, 0);
  const values = page.getByTestId("explanation").locator("[data-v]:visible");
  console.log("inspectable values:", await values.count(), "| concept words:", await page.getByTestId("explanation").locator("[data-concept]:visible").count());
  await values.last().click();
  await page.waitForTimeout(400);
  await shot(page, "inspector-computed-dark");
  console.log("inspector:", (await page.getByRole("complementary", { name: "Inspecteur" }).innerText()).replace(/\n+/g, " | ").slice(0, 500));
  await page.keyboard.press("Escape");
  await page.getByTestId("explanation").locator("[data-concept]:visible").first().click();
  await page.waitForTimeout(400);
  await shot(page, "inspector-concept-dark");
  console.log("concept:", (await page.getByRole("complementary", { name: "Inspecteur" }).innerText()).replace(/\n+/g, " | ").slice(0, 500));
  await page.keyboard.press("Escape");
  section("How does one learn that values can be clicked?");
  console.log("cursor on a value:", await values.first().evaluate((el) => getComputedStyle(el).cursor), "| title:", await values.first().getAttribute("title"), "| aria-label:", await values.first().getAttribute("aria-label"));
  console.log("text mentioning inspect/cliquer on the page:", (await page.locator("main").innerText()).match(/[^.|\n]*(cliqu|inspect)[^.|\n]*/gi));

  section("PRACTICE determinant: full run");
  await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
  await page.waitForTimeout(900);
  const practice = page.getByTestId("practice");
  for (let q = 1; q <= 6; q++) {
    const text = (await practice.innerText()).replace(/\n+/g, " | ");
    console.log(`Q${q}:`, text.slice(-420));
    const validate = page.getByTestId("validate").first();
    if (!(await validate.count())) break;
    const option = practice.locator("[data-option]").first();
    if (await option.count()) await option.click();
    for (const box of await practice.getByRole("textbox").all()) await box.fill("1");
    await validate.click();
    await page.waitForTimeout(600);
    if (q === 1) await shot(page, "practice-det-feedback-dark");
    console.log("  feedback:", (await practice.locator("[role=status], [role=alert]").allInnerTexts()).join(" / ").replace(/\n+/g, " ").slice(0, 300));
    const see = practice.getByRole("button", { name: "Voir la correction" }).first();
    if ((await see.count()) && (await see.isEnabled())) { await see.click(); await page.waitForTimeout(500); if (q === 1) await tallShot(page, "practice-det-correction-dark"); }
    const next = practice.getByRole("button", { name: "Suivant" });
    if ((await next.count()) && (await next.isEnabled())) { await next.click(); await page.waitForTimeout(500); } else break;
  }
  await tallShot(page, "practice-det-end-dark");
  console.log("END:", (await practice.innerText()).replace(/\n+/g, " | ").slice(-500));
  await browser.close();
}
{
  const { browser, page } = await open({ width: 1920, height: 1080 });
  await shot(page, "home-1920");
  await go(page, "m/algebre/pivot-gauss");
  await example(page, 0);
  await shot(page, "pivot-1920");
  await page.getByTestId("explanation").locator("[data-v]:visible").nth(14).click();
  await page.waitForTimeout(400);
  await shot(page, "pivot-inspector-1920");
  await browser.close();
}

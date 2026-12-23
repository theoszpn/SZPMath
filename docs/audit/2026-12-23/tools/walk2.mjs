// Second walk: the student tasks end to end (practice with a wrong answer, history, export, keyboard only),
// then what the home page and the statistics show after some use.
import { open, go, shot, tallShot, aria, example } from "./lib.mjs";

const { browser, page } = await open();
const section = (t) => console.log(`\n===== ${t} =====`);
const focus = () => page.evaluate(() => {
  const el = document.activeElement;
  if (!el || el === document.body) return "body";
  return `${el.tagName.toLowerCase()}[${el.getAttribute("role") ?? ""}] «${(el.getAttribute("aria-label") ?? el.innerText ?? "").replace(/\s+/g, " ").slice(0, 40)}»`;
});

section("KEYBOARD: from a cold start on the home page");
for (let i = 1; i <= 6; i++) { await page.keyboard.press("Tab"); console.log(i, await focus()); }

section("KEYBOARD: search to Gauss, Enter");
await page.keyboard.press("Control+k");
await page.keyboard.type("gauss");
await page.waitForTimeout(400);
await page.keyboard.press("Enter");
await page.waitForTimeout(800);
console.log("url:", page.url(), "| focus after navigation:", await focus());
let tabs = 0;
while (tabs < 60) { await page.keyboard.press("Tab"); tabs++; if ((await focus()).includes("Ligne 1, colonne 1")) break; }
console.log("Tab presses from navigation to the first cell:", tabs);
await page.keyboard.type("1");
await page.keyboard.press("ArrowRight"); console.log("ArrowRight →", await focus());
await page.keyboard.press("ArrowDown"); console.log("ArrowDown →", await focus());
await page.keyboard.press("Enter"); await page.waitForTimeout(600); console.log("Enter →", await focus(), "| explanation:", await page.getByTestId("explanation").count());
await page.keyboard.press("Control+Enter"); await page.waitForTimeout(900);
console.log("Ctrl+Enter → explanation:", await page.getByTestId("explanation").count(), "| focus:", await focus());
tabs = 0;
let firstValue = "";
while (tabs < 80) { await page.keyboard.press("Tab"); tabs++; const f = await page.evaluate(() => document.activeElement?.closest("[data-testid=explanation]") ? (document.activeElement.dataset.v ? "value" : document.activeElement.dataset.concept ? "concept" : document.activeElement.tagName) : ""); if (f) { firstValue = f; break; } }
console.log(`Tab presses from the solve to the first focusable thing of the explanation: ${tabs} (${firstValue})`);
await page.keyboard.press("Enter"); await page.waitForTimeout(400);
console.log("Enter on it → inspector open:", await page.getByRole("complementary", { name: "Inspecteur" }).count(), "| focus:", await focus());
await shot(page, "kbd-inspector");
await page.keyboard.press("Escape"); await page.waitForTimeout(200);
console.log("Escape → focus back on:", await focus());

section("PASTE into a cell: a spreadsheet block");
await go(page, "m/algebre/determinant");
const c11 = page.getByRole("textbox", { name: "Ligne 1, colonne 1" });
await c11.click();
await page.evaluate(() => {
  const data = new DataTransfer();
  data.setData("text/plain", "1\t2\n3\t4");
  document.activeElement.dispatchEvent(new ClipboardEvent("paste", { clipboardData: data, bubbles: true, cancelable: true }));
});
await page.waitForTimeout(300);
console.log("cells after pasting «1⇥2↵3⇥4» in cell (1,1):", JSON.stringify(await page.locator("main input[type=text], main input:not([type])").evaluateAll((els) => els.slice(0, 4).map((e) => e.value))));

section("HISTORY: two solves, then the history button");
await go(page, "m/algebre/pivot-gauss");
await example(page, 0);
await example(page, 2);
await page.getByRole("button", { name: "Historique" }).first().click();
await page.waitForTimeout(300);
await shot(page, "history-filled");
await aria(page, "[role=dialog]");
await page.keyboard.press("Escape");

section("EXPORT");
await page.getByRole("button", { name: "Exporter" }).click();
const download = page.waitForEvent("download", { timeout: 15000 }).catch(() => null);
await page.getByRole("dialog", { name: "Exporter" }).getByRole("button", { name: "Image PNG" }).click();
const d = await download;
console.log("PNG download:", d ? d.suggestedFilename() : "none within 15 s");
await page.waitForTimeout(500);
await shot(page, "export-after");
console.log("status/toast after export:", JSON.stringify(await page.locator("[role=status], [role=alert]").allInnerTexts()));

section("PRACTICE: wrong answers, help, correction");
await page.getByRole("radiogroup", { name: "Mode" }).getByText("Entraînement").click();
await page.waitForTimeout(900);
await shot(page, "practice-start");
const practice = page.getByTestId("practice");
await practice.getByRole("textbox").first().fill("7");
for (const box of await practice.getByRole("textbox").all()) if (!(await box.inputValue())) await box.fill("1");
await page.getByTestId("validate").first().click();
await page.waitForTimeout(700);
await shot(page, "practice-wrong-1");
console.log("feedback 1:", (await practice.innerText()).split("\n").filter((l) => /revoir|Pas encore|faux|juste|Indice|essai|erreur|correct/i.test(l)).join(" | ").slice(0, 600));
await page.getByTestId("validate").first().click();
await page.waitForTimeout(700);
console.log("feedback 2 (same answer again):", (await practice.innerText()).split("\n").filter((l) => /revoir|Pas encore|faux|juste|Indice|essai|erreur|correct/i.test(l)).join(" | ").slice(0, 600));
await practice.getByRole("button", { name: "Reprendre pas à pas" }).click().catch(() => console.log("no « Reprendre pas à pas »"));
await page.waitForTimeout(700);
await tallShot(page, "practice-guided");
console.log("guided:", (await practice.innerText()).replace(/\n+/g, " | ").slice(0, 900));
await practice.getByRole("button", { name: "Voir la correction" }).first().click().catch(() => console.log("no « Voir la correction »"));
await page.waitForTimeout(700);
await tallShot(page, "practice-correction");
console.log("after correction, buttons:", JSON.stringify(await practice.getByRole("button").allInnerTexts()));
// Go on to the end with whatever is asked: click Suivant while it is enabled.
for (let i = 0; i < 6; i++) {
  const next = practice.getByRole("button", { name: "Suivant" });
  if (!(await next.count()) || !(await next.isEnabled())) break;
  await next.click();
  await page.waitForTimeout(500);
  const see = practice.getByRole("button", { name: "Voir la correction" }).first();
  if (await see.count()) { await see.click(); await page.waitForTimeout(400); }
}
await tallShot(page, "practice-end");
console.log("end of the run:", (await practice.innerText()).replace(/\n+/g, " | ").slice(-700));

section("STATISTICS after one run");
await go(page, "statistiques");
await tallShot(page, "statistics-filled");
console.log((await page.locator("main").innerText()).replace(/\n+/g, " | ").slice(0, 1500));

section("HOME after use");
await go(page, "");
await tallShot(page, "home-used");
console.log((await page.locator("main").innerText()).replace(/\n+/g, " | ").slice(0, 1200));

section("RELOAD: is the last exercise still there?");
await go(page, "m/algebre/pivot-gauss");
await page.reload();
await page.waitForSelector('html[data-engine="ready"]');
await page.waitForTimeout(800);
console.log("cells after reload:", JSON.stringify(await page.locator("main input").evaluateAll((els) => els.slice(0, 4).map((e) => e.value))), "| explanation:", await page.getByTestId("explanation").count());
await shot(page, "pivot-after-reload");
await browser.close();

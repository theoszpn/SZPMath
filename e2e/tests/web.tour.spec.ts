// The guided tour (SPEC §8.12): the welcome of the first launch leads into it; it is given on a real
// page with a solved example, skippable at every step, usable from the keyboard alone, replayable
// from Réglages, and it leaves the student where they were with nothing of theirs changed.
import { expect, test, type Locator, type Page } from "@playwright/test";
import { axe } from "./axe";
import { FIRST_LAUNCH } from "./storage";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
// Unlike every other web test, these start in a browser that has never opened the app.
test.use({ storageState: FIRST_LAUNCH });

const welcome = (page: Page) => page.getByTestId("welcome");
const bubble = (page: Page) => page.getByRole("dialog", { name: /./ }).and(page.locator("[data-tour-step]"));
const ring = (page: Page, kind: "target" | "also") => page.locator(`[data-tour-ring="${kind}"]`);
const inspector = (page: Page) => page.getByRole("complementary", { name: "Inspecteur" });
const seen = (page: Page) => page.evaluate(() => (JSON.parse(localStorage.getItem("szpmath") ?? "{}") as { state?: { welcomeSeen?: boolean } }).state?.welcomeSeen === true);
const stored = (page: Page) => page.evaluate(() => (JSON.parse(localStorage.getItem("szpmath") ?? "{}") as { state?: Record<string, unknown> }).state ?? {});

/** The nine steps in order: their title, and what the ring must surround. */
const STEPS: { id: string; title: string; target: (page: Page) => Locator }[] = [
  { id: "value", title: "Chaque valeur se clique", target: (page) => page.locator("[data-tour-chosen]") },
  { id: "concept", title: "Les mots soulignés aussi", target: (page) => page.locator("[data-tour-chosen]") },
  { id: "practice", title: "À vous de répondre", target: (page) => page.getByRole("radiogroup", { name: "Mode" }) },
  { id: "examples", title: "Des exemples tout prêts", target: (page) => page.getByRole("button", { name: "Exemples" }) },
  { id: "history", title: "Retrouver une saisie", target: (page) => page.getByRole("button", { name: "Historique" }).first() },
  { id: "formulas", title: "Les formules sous la main", target: (page) => page.getByRole("button", { name: "Formulaire" }) },
  { id: "export", title: "Garder une trace", target: (page) => page.getByRole("button", { name: "Exporter" }) },
  { id: "search", title: "Tout trouver avec Ctrl+K", target: (page) => page.getByRole("combobox", { name: "Rechercher" }) },
  { id: "settings", title: "Raccourcis et réglages", target: (page) => page.getByRole("link", { name: "Réglages" }) },
];

async function open(page: Page): Promise<void> {
  await page.goto(ORIGIN);
  await expect(welcome(page)).toContainText("Bienvenue dans SZPMath");
  // The welcome has the keyboard: its chosen tile is focused, and its keys are listened to.
  await expect(welcome(page).locator('[role="radio"][aria-checked="true"]')).toBeFocused();
}

/** Goes through the welcome to its last button, which starts the tour. */
async function finishWelcome(page: Page): Promise<void> {
  while ((await page.getByTestId("welcome-finish").count()) === 0) await page.getByTestId("welcome-next").click();
  await page.getByTestId("welcome-finish").click();
  await expect(welcome(page)).toHaveCount(0);
}

async function start(page: Page): Promise<void> {
  await open(page);
  await finishWelcome(page);
  await expect(bubble(page)).toHaveAttribute("data-tour-step", "value", { timeout: 90_000 });
}

/** The tour is over and the student is back on the home screen, where the first launch began. */
async function backHome(page: Page): Promise<void> {
  await expect(page.getByTestId("tour")).toHaveCount(0);
  await expect(inspector(page)).toHaveCount(0);
  await expect(page).toHaveURL(/#\/$/);
  // The home screen itself, not the page of the example on its way out.
  await expect(page.getByTestId("solve")).toHaveCount(0);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
}

type Rect = { x: number; y: number; width: number; height: number };
const touches = (a: Rect, b: Rect) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
const holds = (outer: Rect, inner: Rect) => inner.x >= outer.x - 1 && inner.y >= outer.y - 1 && inner.x + inner.width <= outer.x + outer.width + 1 && inner.y + inner.height <= outer.y + outer.height + 1;

/** The step on screen is the expected one: its text, its ring around the real element, its bubble beside it and in the window. */
async function expectStep(page: Page, index: number): Promise<void> {
  const step = STEPS[index]!;
  await expect(bubble(page)).toHaveAttribute("data-tour-step", step.id);
  await expect(bubble(page).getByRole("heading")).toHaveText(step.title);
  await expect(bubble(page)).toContainText(`Étape ${index + 1} sur ${STEPS.length}`);
  await expect(step.target(page)).toBeInViewport({ ratio: 1 });
  await expect
    .poll(async () => {
      const [around, target, box] = [await ring(page, "target").boundingBox(), await step.target(page).boundingBox(), await bubble(page).boundingBox()];
      const view = page.viewportSize()!;
      if (!around || !target || !box) return "missing";
      if (!holds(around, target)) return "the ring is not around the element";
      if (touches(box, around)) return "the bubble covers the element";
      if (!holds({ x: 0, y: 0, ...view }, box)) return "the bubble leaves the window";
      return "ok";
    }, { message: step.id })
    .toBe("ok");
}

/** The inspector the step opened leaves in view what it explains. */
async function uncovered(page: Page): Promise<void> {
  const [panel, chosen] = [await inspector(page).boundingBox(), await page.locator("[data-tour-chosen]").boundingBox()];
  expect(panel && chosen && !touches(panel, chosen)).toBe(true);
}

for (const size of [{ width: 1280, height: 680 }, { width: 1920, height: 1080 }]) {
  test(`the tour shows its nine steps on a solved example, forwards and backwards, at ${size.width}×${size.height}`, async ({ page }) => {
    await page.setViewportSize(size);
    await start(page);
    await expect(page).toHaveURL(/#\/m\/algebre\/pivot-gauss$/);

    // A value: the inspector really opens on it, and is highlighted too.
    await expectStep(page, 0);
    await expect(page.locator("[data-tour-chosen]")).toHaveAttribute("data-v", /./);
    await expect(inspector(page).getByTestId("value-view")).toBeVisible();
    await expect(ring(page, "also")).toBeVisible();
    await uncovered(page);
    await expect(bubble(page).getByRole("button", { name: "Précédent" })).toHaveCount(0);

    // A key word: its glossary entry replaces the value.
    await bubble(page).getByRole("button", { name: "Suivant" }).click();
    await expectStep(page, 1);
    await expect(page.locator("[data-tour-chosen]")).toHaveAttribute("data-concept", /./);
    await expect(inspector(page).getByTestId("concept-view")).toBeVisible();
    await uncovered(page);

    // Practice: the page really switches mode, and shows its first question.
    await bubble(page).getByRole("button", { name: "Suivant" }).click();
    await expectStep(page, 2);
    await expect(inspector(page)).toHaveCount(0);
    await expect(page.getByRole("radio", { name: "Entraînement" })).toBeChecked();
    await expect(page.getByTestId("practice").locator("[data-question]").first()).toBeVisible();

    // The tools around the explanation, which is back.
    for (let index = 3; index < STEPS.length; index++) {
      await bubble(page).getByRole("button", { name: "Suivant" }).click();
      await expectStep(page, index);
      await expect(page.locator("[data-tour-chosen]")).toHaveCount(0);
      await expect(page.getByRole("radio", { name: "Explication" })).toBeChecked();
    }

    // Backwards: each step puts the page back in its state.
    for (let index = STEPS.length - 2; index >= 0; index--) {
      await bubble(page).getByRole("button", { name: "Précédent" }).click();
      await expectStep(page, index);
    }
    await expect(inspector(page).getByTestId("value-view")).toBeVisible();

    // The end: the student is back where the tour began, and the welcome is not shown again.
    for (let index = 1; index < STEPS.length; index++) await bubble(page).getByRole("button", { name: "Suivant" }).click();
    await expectStep(page, STEPS.length - 1);
    await bubble(page).getByRole("button", { name: "Terminer" }).click();
    await backHome(page);
    expect(await seen(page)).toBe(true);
    await page.reload();
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(welcome(page)).toHaveCount(0);
  });
}

test("the tour can be left at any step with its button", async ({ page }) => {
  await start(page);
  await bubble(page).getByRole("button", { name: "Suivant" }).click();
  await bubble(page).getByRole("button", { name: "Suivant" }).click();
  await expectStep(page, 2);
  await bubble(page).getByRole("button", { name: "Passer la visite" }).click();
  await backHome(page);
  // The page the tour used is left in its usual state, without the tour's example.
  await page.evaluate(() => { location.hash = "#/m/algebre/pivot-gauss"; });
  await expect(page.getByRole("radio", { name: "Explication" })).toBeChecked();
  await expect(page.getByTestId("explanation")).toHaveCount(0);
  expect(await seen(page)).toBe(true);
});

test("the tour can be left while it is being prepared", async ({ page }) => {
  await open(page);
  await finishWelcome(page);
  await expect(bubble(page)).toBeVisible();
  await page.keyboard.press("Escape");
  await backHome(page);
  await expect(page.getByRole("alertdialog")).toHaveCount(0);
});

test("Échap leaves the tour before anything else, and the page cannot be used behind it", async ({ page }) => {
  await start(page);
  // The page behind is out of reach: a click on it does nothing, and the shortcuts wait.
  await page.mouse.click(200, 300);
  await page.keyboard.press("Control+k");
  await expect(page.getByRole("combobox", { name: "Rechercher" })).not.toBeFocused();
  await expectStep(page, 0);
  // The inspector is open, and Échap normally closes it, then asks to go back to the menu: the tour takes it first.
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("tour")).toHaveCount(0);
  await expect(page.getByRole("alertdialog")).toHaveCount(0);
  await backHome(page);
  expect(await seen(page)).toBe(true);
});

test("the tour is usable from the keyboard alone and tells assistive technology what it shows", async ({ page }) => {
  await open(page);
  // Entrée goes through the welcome, and at its end into the tour.
  for (const id of ["theme", "notation", "rounding"]) {
    await expect(page.getByTestId(`welcome-step-${id}`)).toBeVisible();
    await page.keyboard.press("Enter");
  }
  await expect(welcome(page)).toHaveCount(0);
  await expect(bubble(page)).toHaveAttribute("data-tour-step", "value", { timeout: 90_000 });
  // A modal dialog named by its title and described by its text; the keyboard is on its main button.
  await expect(bubble(page)).toHaveAttribute("aria-modal", "true");
  await expect(bubble(page)).toHaveAccessibleName("Chaque valeur se clique");
  await expect(bubble(page)).toHaveAccessibleDescription(/ouvre l'inspecteur/);
  await expect(bubble(page).getByRole("button", { name: "Suivant" })).toBeFocused();

  // Tab stays in the bubble.
  for (let i = 0; i < 6; i++) {
    await page.keyboard.press("Tab");
    expect(await page.evaluate(() => document.activeElement?.closest("[data-tour-step]") !== null)).toBe(true);
  }

  // Entrée on the focused button and the arrows both move through the steps; the focus follows.
  await bubble(page).getByRole("button", { name: "Suivant" }).focus();
  await page.keyboard.press("Enter");
  await expectStep(page, 1);
  await expect(bubble(page).getByRole("button", { name: "Suivant" })).toBeFocused();
  await page.keyboard.press("ArrowRight");
  await expectStep(page, 2);
  await page.keyboard.press("ArrowLeft");
  await expectStep(page, 1);
  for (let index = 2; index < STEPS.length; index++) {
    await page.keyboard.press("Enter");
    await expectStep(page, index);
  }
  await expect(bubble(page).getByRole("button", { name: "Terminer" })).toBeFocused();
  await page.keyboard.press("Enter");
  await backHome(page);
});

test("the tour does not move when reduced motion is asked for", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await start(page);
  const moving = await page.getByTestId("tour").evaluate((layer) =>
    [layer, ...layer.querySelectorAll("*")].filter((element) => {
      const style = getComputedStyle(element);
      return [style.animationDuration, style.transitionDuration].some((value) => value.split(",").some((part) => parseFloat(part) > 0.001));
    }).length,
  );
  expect(moving).toBe(0);
});

test("Réglages replays the tour and gets the student back, and erasing the local data shows the welcome again at the next launch", async ({ page }) => {
  await open(page);
  await page.getByTestId("welcome-skip").click();
  await page.evaluate(() => { location.hash = "#/reglages"; });
  await page.getByRole("button", { name: "Revoir la visite" }).click();
  await expect(bubble(page)).toHaveAttribute("data-tour-step", "value", { timeout: 90_000 });
  await expect(page).toHaveURL(/pivot-gauss$/);
  await expectStep(page, 0);
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("tour")).toHaveCount(0);
  // Back in Réglages, on the button that started it.
  await expect(page).toHaveURL(/#\/reglages$/);
  await expect(page.getByRole("button", { name: "Revoir la visite" })).toBeFocused();

  await page.getByRole("button", { name: "Tout effacer" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Effacer" }).click();
  // Not in the middle of what the student is doing: at the next launch.
  await expect(page.getByRole("alertdialog")).toHaveCount(0);
  await expect(welcome(page)).toHaveCount(0);
  await page.reload();
  await expect(welcome(page)).toContainText("Bienvenue dans SZPMath");
});

test("the tour changes nothing of the student's: what was typed, the history, the recent pages and the folded sidebar come back", async ({ page }) => {
  const typed = { matrix: [["7", "8", "1"], ["9", "10", "2"]], method: "gauss" };
  const state = { welcomeSeen: true, sidebarOpen: false, recents: ["/m/analyse/derivation"], lastPage: { analyse: "derivation" }, pages: { "pivot-gauss": typed } };
  await page.addInitScript((value) => { if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value); }, JSON.stringify({ state, version: 1 }));
  await page.goto(`${ORIGIN}/#/reglages`);
  await page.getByRole("button", { name: "Revoir la visite" }).click();
  await expect(bubble(page)).toHaveAttribute("data-tour-step", "value", { timeout: 90_000 });
  for (let index = 1; index < STEPS.length; index++) await bubble(page).getByRole("button", { name: "Suivant" }).click();
  await bubble(page).getByRole("button", { name: "Terminer" }).click();
  await expect(page.getByTestId("tour")).toHaveCount(0);
  await expect(page).toHaveURL(/#\/reglages$/);
  await expect.poll(async () => { const now = await stored(page); return JSON.stringify([now["pages"], now["recents"], now["lastPage"], now["sidebarOpen"]]); }).toBe(JSON.stringify([state.pages, state.recents, state.lastPage, false]));
  // The example the tour solved is not in the input history.
  await page.evaluate(() => { location.hash = "#/m/algebre/pivot-gauss"; });
  await page.getByRole("button", { name: "Historique" }).first().click();
  await expect(page.getByRole("dialog", { name: "Historique" })).toContainText("Aucune");
});

test("a step whose element is not on screen is shown as a centred card", async ({ page }) => {
  await start(page);
  for (let index = 1; index <= 4; index++) await bubble(page).getByRole("button", { name: "Suivant" }).click();
  await expectStep(page, 4);
  // The formula button is taken away, as on a page that has none.
  await page.evaluate(() => document.querySelector('[data-tour="formulas"]')?.remove());
  await bubble(page).getByRole("button", { name: "Suivant" }).click();
  await expect(bubble(page)).toHaveAttribute("data-tour-step", "formulas", { timeout: 15_000 });
  await expect(bubble(page).getByRole("heading")).toHaveText("Les formules sous la main");
  await expect(ring(page, "target")).toHaveCount(0);
  await expect
    .poll(async () => {
      const box = await bubble(page).boundingBox();
      const view = page.viewportSize()!;
      return box ? Math.abs(box.x + box.width / 2 - view.width / 2) + Math.abs(box.y + box.height / 2 - view.height / 2) : -1;
    })
    .toBeLessThan(4);
  // The tour goes on from there.
  await bubble(page).getByRole("button", { name: "Suivant" }).click();
  await expectStep(page, 6);
});

for (const theme of ["light", "dark"] as const) {
  test(`every step of the tour passes the accessibility rules in the ${theme} theme`, async ({ page }) => {
    await page.addInitScript((value) => { if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value); }, JSON.stringify({ state: { theme }, version: 1 }));
    await start(page);
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
    for (let index = 0; index < STEPS.length; index++) {
      if (index > 0) await bubble(page).getByRole("button", { name: "Suivant" }).click();
      await expectStep(page, index);
      expect(await axe(page, "[data-tour-step]"), STEPS[index]!.id).toEqual([]);
    }
  });
}

test("the tour is right in the dark theme too", async ({ page }) => {
  await page.addInitScript(() => {
    if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", JSON.stringify({ state: { theme: "dark" }, version: 1 }));
  });
  await start(page);
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expectStep(page, 0);
  // The bubble is a raised surface of the theme, with readable text.
  const [surface, ink] = await bubble(page).evaluate((element) => [getComputedStyle(element).backgroundColor, getComputedStyle(element).color]);
  expect(surface).not.toBe("rgb(255, 255, 255)");
  expect(ink).not.toBe(surface);
});

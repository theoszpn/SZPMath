// The welcome of the first launch (SPEC §8.12): shown once on a full window, a few choices each
// applied and stored at once, Passer always there, usable from the keyboard alone; finishing leads
// into the guided tour, skipping opens nothing.
import { expect, test, type Page } from "@playwright/test";
import { axe } from "./axe";
import { FIRST_LAUNCH } from "./storage";

const ORIGIN = process.env.SZP_ORIGIN ?? "http://localhost:4173";
// Unlike the other web tests, these start in a browser that has never opened the app.
test.use({ storageState: FIRST_LAUNCH });

const welcome = (page: Page) => page.getByTestId("welcome");
const step = (page: Page, id: string) => page.getByTestId(`welcome-step-${id}`);
const stored = (page: Page) => page.evaluate(() => (JSON.parse(localStorage.getItem("szpmath") ?? "{}") as { state?: Record<string, unknown> }).state ?? {});
const seed = (page: Page, state: object) =>
  page.addInitScript((value) => { if (!localStorage.getItem("szpmath")) localStorage.setItem("szpmath", value); }, JSON.stringify({ state, version: 1 }));
/** The desktop shell's bridge, as the page sees it: the update check exists. */
const desktop = (page: Page) =>
  page.addInitScript(() => {
    (window as unknown as { szpmathDesktop: unknown }).szpmathDesktop = { platform: "test", latestVersion: async () => null, openReleases: async () => undefined };
  });

async function open(page: Page): Promise<void> {
  await page.goto(ORIGIN);
  await expect(welcome(page)).toBeVisible();
  await expect(step(page, "theme")).toBeVisible();
  // The welcome has the keyboard: its chosen tile is focused, and its keys are listened to.
  await expect(step(page, "theme").locator('[role="radio"][aria-checked="true"]')).toBeFocused();
}

test("a first launch shows the welcome over the whole window, and nothing behind it can be used", async ({ page }) => {
  await open(page);
  await expect(welcome(page)).toHaveAttribute("aria-modal", "true");
  await expect(welcome(page)).toHaveAccessibleName("Bienvenue dans SZPMath");
  await expect(welcome(page).getByRole("heading", { level: 1 })).toHaveText("Bienvenue dans SZPMath");
  await expect(welcome(page)).toContainText("Étape 1 sur 3");
  await expect(welcome(page).getByRole("img", { name: "SZPMath" })).toBeVisible();
  const [box, view] = [await welcome(page).boundingBox(), page.viewportSize()!];
  expect(box).toEqual({ x: 0, y: 0, width: view.width, height: view.height });
  // Nothing is stored before a choice is made or the welcome is left.
  expect((await stored(page))["welcomeSeen"]).not.toBe(true);
  // The application's shortcuts wait, and Tab stays inside.
  await page.keyboard.press("Control+k");
  await expect(page.getByRole("combobox", { name: "Rechercher" })).not.toBeFocused();
  for (let i = 0; i < 8; i++) {
    await page.keyboard.press("Tab");
    expect(await page.evaluate(() => document.activeElement?.closest('[data-testid="welcome"]') !== null)).toBe(true);
  }
  await expect(page.getByTestId("welcome-back")).toHaveCount(0);
  await expect(page.getByTestId("welcome-skip")).toBeVisible();
});

test("each choice is applied at once and stored, and Retour finds it again", async ({ page }) => {
  await open(page);
  // Theme: the window behind the choice changes with it.
  await expect(page.getByTestId("welcome-theme-light")).toBeChecked();
  await page.getByTestId("welcome-theme-dark").click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.getByTestId("welcome-theme-dark")).toBeChecked();
  expect((await stored(page))["theme"]).toBe("dark");
  await page.emulateMedia({ colorScheme: "light" });
  await page.getByTestId("welcome-theme-system").click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  expect((await stored(page))["theme"]).toBe("system");
  // The miniatures keep their own theme whatever the window's.
  const miniatures = await page.getByTestId("welcome-theme-dark").locator("[data-theme]").evaluateAll((all) => all.map((mini) => getComputedStyle(mini).backgroundColor));
  const light = await page.getByTestId("welcome-theme-light").locator("[data-theme]").evaluateAll((all) => all.map((mini) => getComputedStyle(mini).backgroundColor));
  expect(miniatures[0]).not.toBe(light[0]);

  // The writing of systems.
  await page.getByTestId("welcome-next").click();
  await expect(welcome(page)).toContainText("Étape 2 sur 3");
  await expect(page.getByTestId("welcome-notation-matrix")).toBeChecked();
  await expect(page.getByTestId("welcome-notation-matrix").locator(".katex").first()).toBeVisible();
  await page.getByTestId("welcome-notation-brace").click();
  await expect(page.getByTestId("welcome-notation-brace")).toBeChecked();
  expect((await stored(page))["systemDisplay"]).toBe("brace");

  // Rounding: the sample is rewritten with the decimals chosen.
  await page.getByTestId("welcome-next").click();
  await expect(welcome(page)).toContainText("Étape 3 sur 3");
  const general = page.getByTestId("welcome-rounding-general");
  await expect(general.locator("[data-sample]")).toContainText("0,67");
  await general.getByRole("combobox").selectOption("4");
  await expect(general.locator("[data-sample]")).toContainText("0,6667");
  const probability = page.getByTestId("welcome-rounding-probability");
  await expect(probability.locator("[data-sample]")).toContainText("0,1667");
  await probability.getByRole("combobox").selectOption("2");
  await expect(probability.locator("[data-sample]")).toContainText("0,17");
  expect((await stored(page))["rounding"]).toEqual({ general: 4, probability: 2 });

  // Back: the earlier choices are still the ones shown.
  await page.getByTestId("welcome-back").click();
  await expect(page.getByTestId("welcome-notation-brace")).toBeChecked();
  await page.getByTestId("welcome-back").click();
  await expect(page.getByTestId("welcome-theme-system")).toBeChecked();
  expect((await stored(page))["welcomeSeen"]).not.toBe(true);
});

test("Passer closes the welcome for good and opens nothing", async ({ page }) => {
  await open(page);
  await page.getByTestId("welcome-next").click();
  await page.getByTestId("welcome-skip").click();
  await expect(welcome(page)).toHaveCount(0);
  await expect(page.getByTestId("tour")).toHaveCount(0);
  expect(new URL(page.url()).hash).toMatch(/^(#\/)?$/);
  expect((await stored(page))["welcomeSeen"]).toBe(true);
  await page.reload();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(welcome(page)).toHaveCount(0);
});

test("Terminer closes the welcome for good and starts the guided tour", async ({ page }) => {
  await open(page);
  await page.getByTestId("welcome-next").click();
  await page.getByTestId("welcome-next").click();
  await expect(welcome(page)).toContainText("visite guidée");
  await page.getByTestId("welcome-finish").click();
  await expect(welcome(page)).toHaveCount(0);
  expect((await stored(page))["welcomeSeen"]).toBe(true);
  await expect(page.locator("[data-tour-step]")).toBeVisible();
  await expect(page.locator('[data-tour-step="value"]')).toBeVisible({ timeout: 90_000 });
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("tour")).toHaveCount(0);
  await page.reload();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(welcome(page)).toHaveCount(0);
});

test("Échap skips the welcome", async ({ page }) => {
  await open(page);
  await page.keyboard.press("Escape");
  await expect(welcome(page)).toHaveCount(0);
  await expect(page.getByTestId("tour")).toHaveCount(0);
  // Échap was the welcome's alone: the shell did not also ask to go back to the home screen.
  await expect(page.getByRole("alertdialog")).toHaveCount(0);
  expect((await stored(page))["welcomeSeen"]).toBe(true);
});

test("the welcome is usable from the keyboard alone: the arrows choose, Entrée goes on", async ({ page }) => {
  await open(page);
  // Each step starts on its choice.
  await expect(page.getByTestId("welcome-theme-light")).toBeFocused();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByTestId("welcome-theme-dark")).toBeFocused();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.keyboard.press("Enter");
  await expect(step(page, "notation")).toBeVisible();
  await expect(page.getByTestId("welcome-notation-matrix")).toBeFocused();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByTestId("welcome-notation-brace")).toBeChecked();
  // Entrée on Retour is that button's own.
  await page.getByTestId("welcome-back").focus();
  await page.keyboard.press("Enter");
  await expect(step(page, "theme")).toBeVisible();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Enter");
  await expect(step(page, "rounding")).toBeVisible();
  await expect(page.getByTestId("welcome-rounding-general").getByRole("combobox")).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(welcome(page)).toHaveCount(0);
  await expect(page.locator("[data-tour-step]")).toBeVisible();
  expect(await stored(page)).toMatchObject({ welcomeSeen: true, theme: "dark", systemDisplay: "brace" });
});

test("the desktop app is also asked about the update check, the one step the web build leaves out", async ({ page }) => {
  await desktop(page);
  await open(page);
  await expect(welcome(page)).toContainText("Étape 1 sur 4");
  for (let i = 0; i < 3; i++) await page.getByTestId("welcome-next").click();
  await expect(step(page, "update")).toBeVisible();
  await expect(welcome(page)).toContainText("Étape 4 sur 4");
  const check = page.getByTestId("welcome-update").getByRole("switch", { name: "Signaler les nouvelles versions" });
  await expect(check).toBeChecked();
  await expect(check).toBeFocused();
  await check.click();
  await expect(check).not.toBeChecked();
  expect((await stored(page))["updateCheck"]).toBe(false);
  await expect(page.getByTestId("welcome-finish")).toBeVisible();
});

test("an installation from before the welcome meets it once and keeps its settings", async ({ page }) => {
  const before = { theme: "dark", systemDisplay: "brace", rounding: { general: 3, probability: 5 }, favourites: ["/m/algebre/determinant"], recents: ["/m/analyse/derivation"] };
  await seed(page, before);
  await open(page);
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.getByTestId("welcome-theme-dark")).toBeChecked();
  await page.getByTestId("welcome-skip").click();
  expect(await stored(page)).toMatchObject({ ...before, welcomeSeen: true });
  await page.reload();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(welcome(page)).toHaveCount(0);
  expect(await stored(page)).toMatchObject({ ...before, welcomeSeen: true });
});

test("a stored value that is not `true` does not count as seen", async ({ page }) => {
  await seed(page, { welcomeSeen: "yes", theme: "dark" });
  await open(page);
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

test("Réglages shows the welcome again, and skipping it gives the keyboard back", async ({ page }) => {
  await seed(page, { welcomeSeen: true });
  await page.goto(`${ORIGIN}/#/reglages`);
  await expect(welcome(page)).toHaveCount(0);
  const again = page.getByRole("button", { name: "Revoir l'accueil" });
  await again.click();
  await expect(step(page, "theme").locator('[role="radio"][aria-checked="true"]')).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(welcome(page)).toHaveCount(0);
  await expect(page).toHaveURL(/#\/reglages$/);
  await expect(again).toBeFocused();
  expect((await stored(page))["welcomeSeen"]).toBe(true);
});

for (const theme of ["light", "dark"] as const) {
  test(`every step of the welcome passes the accessibility rules and fits a small window, in the ${theme} theme`, async ({ page }) => {
    await page.setViewportSize({ width: 1100, height: 640 });
    await desktop(page);
    await seed(page, { theme });
    await open(page);
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
    for (const id of ["theme", "notation", "rounding", "update"]) {
      await expect(step(page, id)).toBeVisible();
      expect(await axe(page, '[data-testid="welcome"]'), id).toEqual([]);
      // Everything is in the window: the step's content and the buttons, with nothing to scroll sideways.
      await expect(step(page, id)).toBeInViewport({ ratio: 1 });
      await expect(page.getByTestId("welcome-skip")).toBeInViewport({ ratio: 1 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      if (id !== "update") await page.getByTestId("welcome-next").click();
    }
  });
}

test("in a very small window the welcome scrolls and keeps its buttons in view", async ({ page }) => {
  await page.setViewportSize({ width: 520, height: 420 });
  await open(page);
  await expect(page.getByTestId("welcome-skip")).toBeInViewport({ ratio: 1 });
  await expect(page.getByTestId("welcome-next")).toBeInViewport({ ratio: 1 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.getByTestId("welcome-theme-dark").scrollIntoViewIfNeeded();
  await page.getByTestId("welcome-theme-dark").click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

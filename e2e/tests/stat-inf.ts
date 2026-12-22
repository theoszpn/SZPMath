// Checks shared by the pages of the Statistique inférentielle module.
import { expect, type Page } from "@playwright/test";

/** No control of the form is cut: every choice, field and group fits its own box, and the form does not scroll sideways. */
export async function expectNoOverflow(page: Page, { table = false }: { table?: boolean } = {}): Promise<void> {
  const cut = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>('[role="radiogroup"], [role="radiogroup"] button, input:not([data-cell]), select, label')]
      .filter((element) => element.offsetParent !== null && element.scrollWidth > element.clientWidth + 1)
      .map((element) => element.getAttribute("aria-label") ?? element.textContent?.trim().slice(0, 40) ?? element.tagName),
  );
  expect(cut).toEqual([]);
  if (table) return;
  const sideways = await page.evaluate(() => {
    const form = document.querySelector<HTMLElement>('[class*="splitLeft"]');
    return form ? form.scrollWidth - form.clientWidth : 0;
  });
  expect(sideways).toBeLessThanOrEqual(1);
}

/** The statement of a practice exercise is never empty: it shows the data the questions are about. */
export async function expectStatement(page: Page): Promise<void> {
  const statement = page.getByTestId("practice").locator('[class*="statement"]');
  await expect(statement.locator(".katex").first()).toBeVisible();
}

// Checks shared by the specs of the Probabilités pages.
import { expect, type Page } from "@playwright/test";

/** The choice controls of the input column hold their options: no segment is cut and none spills out of its group. */
export async function expectNoSpill(page: Page): Promise<void> {
  const spilled = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>('[role="radiogroup"]')].flatMap((group) => {
      const frame = group.getBoundingClientRect();
      return [...group.querySelectorAll<HTMLElement>('button, label')]
        .filter((option) => option.scrollWidth > option.clientWidth + 1 || option.getBoundingClientRect().right > frame.right + 1)
        .map((option) => `${group.getAttribute("aria-label")}: ${option.textContent}`);
    }),
  );
  expect(spilled).toEqual([]);
}

/** A number field is named on screen as well as for assistive technology: its name is drawn in front of the value. */
export async function expectNamed(page: Page, label: string): Promise<void> {
  await expect(page.getByRole("textbox", { name: label, exact: true }).locator("xpath=..").locator(".katex")).toHaveCount(1);
}

/** What a practice exercise states: the situation, the law or the event, before the first question. */
export async function expectStatement(page: Page): Promise<void> {
  const statement = page.getByTestId("practice").locator('[class*="_statement_"]');
  await expect(statement).toBeVisible();
  expect(((await statement.innerText()).replace("Énoncé", "")).trim().length).toBeGreaterThan(3);
}

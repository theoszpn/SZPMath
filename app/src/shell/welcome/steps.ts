// The steps of the welcome (SPEC §8.12). The update check is asked about only where it exists:
// in the desktop app.
export type WelcomeStep = "theme" | "notation" | "rounding" | "update";

export function welcomeSteps(canCheckForUpdate: boolean): WelcomeStep[] {
  return canCheckForUpdate ? ["theme", "notation", "rounding", "update"] : ["theme", "notation", "rounding"];
}

/** The step `by` further on, staying within the list; a step no longer listed counts as the last. */
export function moveStep(steps: WelcomeStep[], current: WelcomeStep, by: 1 | -1): WelcomeStep {
  const at = steps.indexOf(current);
  const from = at < 0 ? steps.length - 1 : at;
  return steps[Math.min(steps.length - 1, Math.max(0, from + by))]!;
}

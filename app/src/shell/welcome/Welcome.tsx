// The first launch (SPEC §8.12): a few choices on a calm full window, each applied at once, then the
// guided tour. Passer is always there; finishing or skipping is remembered.
import { useCallback, useEffect, useRef, useState } from "react";
import { create } from "zustand";
import { Button } from "../../components/Button";
import { cx } from "../../components/cx";
import { Logo } from "../../components/Logo";
import { t } from "../../i18n";
import { canCheckForUpdate } from "../../platform/update";
import { useStore } from "../../state/store";
import { startTour } from "../Tour";
import { NotationStep, RoundingStep, ThemeStep, UpdateStep } from "./StepViews";
import { moveStep, welcomeSteps, type WelcomeStep } from "./steps";
import styles from "./welcome.module.css";

const CONTENT = { theme: ThemeStep, notation: NotationStep, rounding: RoundingStep, update: UpdateStep };

// Shown at the launch when nothing stored says it was seen. Erasing the local data does not bring it
// up in the middle of what the student is doing: it comes back at the next launch.
const useWelcome = create<{ open: boolean }>(() => ({ open: !useStore.getState().welcomeSeen }));
/** What had the keyboard before the welcome: it gets it back when the welcome is skipped. */
let returnFocus: Element | null = null;

/** Shows the welcome again (Réglages). `from` is the button pressed: a click does not focus it in every browser. */
export function showWelcome(from?: Element | null): void {
  returnFocus = from ?? document.activeElement;
  useStore.getState().set({ welcomeSeen: false });
  useWelcome.setState({ open: true });
}

function close(): void {
  useStore.getState().set({ welcomeSeen: true });
  useWelcome.setState({ open: false });
}

function Open() {
  const ref = useRef<HTMLDivElement>(null);
  const [step, setStep] = useState<WelcomeStep>("theme");
  const steps = welcomeSteps(canCheckForUpdate());
  const at = steps.indexOf(step);
  const last = at === steps.length - 1;

  const skip = useCallback(() => {
    close();
    const back = returnFocus;
    requestAnimationFrame(() => {
      if (back instanceof HTMLElement && back.isConnected) back.focus({ preventScroll: true });
    });
  }, []);
  const forward = useCallback(() => {
    if (!last) return setStep(moveStep(steps, step, 1));
    close();
    startTour(returnFocus);
  }, [last, steps, step]);

  // Each step starts on its choice, or else on the button that goes on.
  useEffect(() => {
    const scope = ref.current;
    const found = scope?.querySelector<HTMLElement>("[data-step] [data-autofocus]") ?? scope?.querySelector<HTMLElement>("[data-step] select, [data-step] [role=switch]") ?? scope?.querySelector<HTMLElement>("[data-forward]");
    found?.focus({ preventScroll: true });
  }, [step]);

  // The welcome takes the keyboard before the shell: Échap skips it, Entrée goes on, and the
  // application's shortcuts wait until it is over. Tab is left to the shell, which keeps it inside.
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Tab") return;
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopImmediatePropagation();
        skip();
      } else if (event.ctrlKey || event.metaKey || event.altKey) event.stopImmediatePropagation();
      else if (event.key === "Enter") {
        // Buttons and switches keep their own Entrée; on a tile already chosen it goes on.
        const target = event.target instanceof Element ? event.target : null;
        const chosen = target?.getAttribute("role") === "radio" && target.getAttribute("aria-checked") === "true";
        if (!chosen && target?.closest("button")) return;
        event.preventDefault();
        forward();
      }
    };
    window.addEventListener("keydown", onKeyDown, true);
    return () => window.removeEventListener("keydown", onKeyDown, true);
  }, [skip, forward]);

  const Step = CONTENT[step];
  return (
    <div ref={ref} className={styles.welcome} role="dialog" aria-modal="true" aria-label={t("welcome.label")} data-accent="brand" data-print="hide" data-testid="welcome">
      <div className={styles.scroll}>
        <div className={styles.column}>
          <Logo size={56} title={t("app.name")} />
          <p className={styles.count} aria-live="polite">
            {t("welcome.count", { step: at + 1, total: steps.length })}
          </p>
          <ol className={styles.dots} aria-hidden>
            {steps.map((each, i) => (
              <li key={each} className={cx(i === at && styles.here, i < at && styles.done)} />
            ))}
          </ol>
          <section key={step} className={styles.step} data-step data-testid={`welcome-step-${step}`} aria-labelledby="welcome-title">
            <h1 id="welcome-title">{t(`welcome.${step}.title`)}</h1>
            <p className={styles.lead}>{t(`welcome.${step}.hint`)}</p>
            <Step />
            {last && <p className={styles.note}>{t("welcome.finish.note")}</p>}
          </section>
        </div>
      </div>
      <footer className={styles.foot}>
        <Button variant="ghost" data-testid="welcome-skip" onClick={skip}>
          {t("welcome.skip")}
        </Button>
        <span className={styles.gap} />
        {at > 0 && (
          <Button data-testid="welcome-back" onClick={() => setStep(moveStep(steps, step, -1))}>
            {t("welcome.back")}
          </Button>
        )}
        <Button variant="primary" data-forward data-testid={last ? "welcome-finish" : "welcome-next"} onClick={forward}>
          {t(last ? "welcome.finish" : "welcome.next")}
        </Button>
      </footer>
    </div>
  );
}

export function Welcome() {
  const open = useWelcome((s) => s.open);
  return open ? <Open /> : null;
}

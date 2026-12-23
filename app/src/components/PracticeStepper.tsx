// Practice mode's step-by-step frame: numbered steps joined by a line, the current
// question below, and Précédent / Suivant. Built from our own controls.
import { Check } from "lucide-react";
import { useState, type ReactNode } from "react";
import { t } from "../i18n";
import { Button } from "./Button";
import styles from "./PracticeStepper.module.css";

export interface PracticeStep {
  title: string;
  content: ReactNode;
}

export function PracticeStepper(props: { steps: PracticeStep[]; onDone?: () => void; step?: number; onStepChange?: (step: number) => void; nextDisabled?: boolean; reached?: number }) {
  const [own, setOwn] = useState(0);
  const current = props.step ?? own;
  const go = (next: number) => {
    setOwn(next);
    props.onStepChange?.(next);
  };
  const last = current === props.steps.length - 1;
  return (
    <div className={styles.stepper}>
      <ol className={styles.track}>
        {props.steps.map((step, i) => (
          <li key={step.title} className={styles.step} data-state={i < current ? "done" : i === current ? "current" : "todo"} aria-current={i === current ? "step" : undefined}>
            <button type="button" className={styles.marker} disabled={i > (props.reached ?? current)} onClick={() => go(i)} aria-label={t("ui.stepper.marker", { number: i + 1, title: step.title })}>
              {i < current ? <Check aria-hidden /> : i + 1}
            </button>
            <span className={styles.title}>{step.title}</span>
          </li>
        ))}
      </ol>
      <div className={styles.content} key={current}>
        {props.steps[current]?.content}
      </div>
      <div className={styles.footer}>
        <Button variant="ghost" disabled={current === 0} onClick={() => go(current - 1)}>
          {t("ui.stepper.back")}
        </Button>
        <Button variant="primary" disabled={props.nextDisabled} onClick={() => (last ? props.onDone?.() : go(current + 1))}>
          {t(last ? "ui.stepper.done" : "ui.stepper.next")}
        </Button>
      </div>
    </div>
  );
}

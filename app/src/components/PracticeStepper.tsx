// Practice mode's step-by-step frame: ReactBits Stepper, coloured from the tokens.
import { useRef, type ReactNode } from "react";
import { t } from "../i18n";
import { resolveTheme, useStore } from "../state/store";
import Stepper, { Step } from "../vendor/react-bits/Stepper";
import { useToken } from "./useToken";

export function PracticeStepper(props: { steps: { title: string; content: ReactNode }[]; onDone?: () => void }) {
  const host = useRef<HTMLDivElement>(null);
  const accent = useToken(host, "--accent");
  const theme = useStore((s) => resolveTheme(s.theme));
  return (
    <div ref={host}>
      <Stepper
        key={`${theme}-${accent}`}
        theme={theme}
        accentColor={accent}
        indicator="numbers"
        frame={false}
        backButtonText={t("ui.stepper.back")}
        nextButtonText={t("ui.stepper.next")}
        completeButtonText={t("ui.stepper.done")}
        onFinalStepCompleted={props.onDone}
      >
        {props.steps.map((step) => (
          <Step key={step.title} title={step.title}>
            {step.content}
          </Step>
        ))}
      </Stepper>
    </div>
  );
}

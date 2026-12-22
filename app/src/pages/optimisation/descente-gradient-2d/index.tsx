// Descente de gradient: a function of two variables, a starting point, a step and a number of
// iterations.
import examples from "../../../../content/fr/examples/descente-gradient-2d.json";
import { Field, NumberField, Select } from "../../../components/Field";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

interface Input {
  f: string;
  x0: string;
  y0: string;
  step: string;
  iterations: number;
}

// The names the engine accepts for the two variables: x and y, or x1 and x2.
const VARIABLES = ["x", "y", "x1", "x2"];
const ITERATIONS = Array.from({ length: 10 }, (_, i) => ({ value: String(i + 1), label: String(i + 1) }));
const EMPTY: Input = { f: "", x0: "0", y0: "0", step: "0,1", iterations: 1 };
const isBlank = (input: Input) => input.f.trim() === "";
const remember = () => [];

export default function DescenteGradient2dPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="descente-gradient-2d"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("dg2.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("dg2.input.function")}</span>
            <ExpressionField variables={VARIABLES} value={input.f} placeholder={t("dg2.input.function.placeholder")} label={t("dg2.input.function")} onChange={(f) => set({ f })} />
            <span className={styles.inputLabel}>{t("dg2.input.hint")}</span>
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("dg2.input.start")}</span>
            <div className={styles.inputRow}>
              <Field label={t("dg2.input.x0")}>
                <NumberField value={input.x0} invalid={invalidField === "x0"} aria-label={t("dg2.input.x0")} onChange={(x0) => set({ x0 })} />
              </Field>
              <Field label={t("dg2.input.y0")}>
                <NumberField value={input.y0} invalid={invalidField === "y0"} aria-label={t("dg2.input.y0")} onChange={(y0) => set({ y0 })} />
              </Field>
            </div>
          </div>
          <div className={styles.inputRow}>
            <Field label={t("dg2.input.step")}>
              <NumberField value={input.step} invalid={invalidField === "step"} aria-label={t("dg2.input.step")} onChange={(step) => set({ step })} />
            </Field>
            <Field label={t("dg2.input.iterations")}>
              <Select label={t("dg2.input.iterations")} value={String(input.iterations)} options={ITERATIONS} onChange={(value) => set({ iterations: Number(value) })} />
            </Field>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

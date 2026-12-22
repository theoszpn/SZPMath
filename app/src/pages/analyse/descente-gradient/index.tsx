// Descente de gradient in one or two variables, and Newton's method.
import examples from "../../../../content/fr/examples/descente-gradient.json";
import { Segmented } from "../../../components/Choice";
import { Field, NumberField, Select } from "../../../components/Field";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Task = "one" | "newton" | "two";
interface Input {
  task: Task;
  f: string;
  x0: string;
  y0: string;
  step: string;
  iterations: number;
}

const EMPTY: Input = { task: "one", f: "", x0: "0", y0: "0", step: "0,1", iterations: 3 };
const isBlank = (input: Input) => input.f.trim() === "";
const remember = () => [];
const iterations = (max: number) => Array.from({ length: max }, (_, i) => ({ value: String(i + 1), label: String(i + 1) }));
// A generated exercise carries a function for each method.
const fromExercise = (exercise: unknown, current: Input): Input => {
  const data = exercise as Partial<Input> & { newton: Partial<Input>; two: Partial<Input> };
  const own = current.task === "newton" ? data.newton : current.task === "two" ? data.two : data;
  const { f, x0, y0, step, iterations: count } = { ...EMPTY, ...own };
  return { task: current.task, f, x0, y0, step, iterations: count };
};

export default function DescenteGradientPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="descente-gradient"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("dsg.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const two = input.task === "two";
        return (
          <>
            <div className={styles.inputGroup}>
              <div className={styles.inputRow}>
                <Segmented<Task>
                  label={t("dsg.input.task")}
                  value={input.task}
                  onChange={(task) => set({ task, iterations: task === "newton" ? Math.min(input.iterations, 6) : input.iterations })}
                  options={(["one", "newton", "two"] as const).map((value) => ({ value, label: t(`dsg.task.${value}`) }))}
                />
              </div>
              <ExpressionField variables={two ? ["x", "y"] : ["x"]} value={input.f} prefix={two ? "f(x, y) =" : "f(x) ="} label={t("dsg.input.f")} onChange={(f) => set({ f })} />
              <span className={styles.inputLabel}>{t(two ? "dsg.input.hint.two" : "dsg.input.hint.one")}</span>
              <span className={styles.inputLabel}>{t("dsg.input.start")}</span>
              <div className={styles.inputRow}>
                {two ? (
                  <Field label={t("dsg.input.x0")}>
                    <NumberField value={input.x0} invalid={invalidField === "x0"} aria-label={t("dsg.input.x0")} onChange={(x0) => set({ x0 })} />
                  </Field>
                ) : (
                  <NumberField value={input.x0} invalid={invalidField === "x0"} aria-label={t("dsg.input.start")} onChange={(x0) => set({ x0 })} />
                )}
                {two && (
                  <Field label={t("dsg.input.y0")}>
                    <NumberField value={input.y0} invalid={invalidField === "y0"} aria-label={t("dsg.input.y0")} onChange={(y0) => set({ y0 })} />
                  </Field>
                )}
              </div>
            </div>
            <div className={styles.inputRow}>
              {input.task !== "newton" && (
                <Field label={t("dsg.input.step")}>
                  <NumberField value={input.step} invalid={invalidField === "step"} aria-label={t("dsg.input.step")} onChange={(step) => set({ step })} />
                </Field>
              )}
              <Field label={t("dsg.input.iterations")}>
                <Select label={t("dsg.input.iterations")} value={String(input.iterations)} options={iterations(input.task === "newton" ? 6 : 10)} onChange={(value) => set({ iterations: Number(value) })} />
              </Field>
            </div>
          </>
        );
      }}
      practice={{ fromExercise }}
    />
  );
}

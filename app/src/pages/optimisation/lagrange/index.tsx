// Multiplicateurs de Lagrange: a function of two or three variables and one equality constraint,
// solved with the Lagrangian or by substitution; and, outside the course, inequality constraints (KKT).
import examples from "../../../../content/fr/examples/lagrange.json";
import { Checkbox, Segmented } from "../../../components/Choice";
import { Tag } from "../../../components/Surface";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Convention = "plus" | "minus";
type Method = "lagrange" | "substitution" | "kkt";
interface Input {
  f: string;
  constraint: string;
  /** Second inequality constraint, used by the KKT method only. */
  constraint2: string;
  convention: Convention;
  positive: boolean;
  method: Method;
  goal: "max" | "min";
}

// The names the engine accepts: x, y, z, or x1, x2, x3.
const VARIABLES = ["x", "y", "z", "x1", "x2", "x3"];
const EMPTY: Input = { f: "", constraint: "", constraint2: "", convention: "plus", positive: true, method: "lagrange", goal: "max" };
const isBlank = (input: Input) => input.f.trim() === "" && input.constraint.trim() === "";
const remember = () => [];

// A new exercise comes with a version for each method; the one of the current method is used.
const fromExercise = (exercise: unknown, current: Input): Input => {
  const { alternatives, ...own } = exercise as Partial<Input> & { alternatives?: Partial<Record<Method, Partial<Input>>> };
  return { ...EMPTY, ...own, ...(alternatives?.[current.method] ?? {}), method: current.method };
};

export default function LagrangePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="lagrange"
      initial={EMPTY}
      isBlank={isBlank}
      examples={(examples as { id: string; name: string; input: Partial<Input> }[]).map((e) => ({ ...e, input: { ...EMPTY, ...e.input } }))}
      actionLabel={t("lag.action")}
      remember={remember}
      form={({ input, set }) => {
        const kkt = input.method === "kkt";
        return (
          <>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("lag.input.method")}</span>
              <div className={styles.inputRow}>
                <Segmented<Method>
                  label={t("lag.input.method")}
                  value={input.method}
                  onChange={(method) => {
                    set({ method });
                    // The explanation on screen was written for the previous method: solve again once the form has the new one.
                    if (!isBlank(input)) window.setTimeout(() => window.dispatchEvent(new Event("szp:run")), 0);
                  }}
                  options={[
                    { value: "lagrange", label: t("lag.method.lagrange") },
                    { value: "substitution", label: t("lag.method.substitution") },
                    { value: "kkt", label: t("lag.method.kkt") },
                  ]}
                />
                {kkt && <Tag tone="note">{t("label.hors-programme")}</Tag>}
              </div>
              <span className={styles.inputLabel}>{t(`lag.method.hint.${input.method}`)}</span>
            </div>
            <div className={styles.inputGroup}>
              {kkt && (
                <div className={styles.inputRow}>
                  <Segmented<"max" | "min">
                    label={t("lag.input.goal")}
                    value={input.goal}
                    onChange={(goal) => set({ goal })}
                    options={[
                      { value: "max", label: t("lag.goal.max") },
                      { value: "min", label: t("lag.goal.min") },
                    ]}
                  />
                </div>
              )}
              <span className={styles.inputLabel}>{t("lag.input.f")}</span>
              <ExpressionField variables={VARIABLES} value={input.f} placeholder={t("lag.input.f.placeholder")} label={t("lag.input.f")} onChange={(f) => set({ f })} />
              <span className={styles.inputLabel}>{kkt ? t("lag.input.constraint1") : t("lag.input.constraint")}</span>
              <ExpressionField
                kind="relation"
                variables={VARIABLES}
                value={input.constraint}
                placeholder={kkt ? t("lag.input.constraint1.placeholder") : t("lag.input.constraint.placeholder")}
                label={kkt ? t("lag.input.constraint1") : t("lag.input.constraint")}
                onChange={(constraint) => set({ constraint })}
              />
              {kkt && (
                <>
                  <span className={styles.inputLabel}>{t("lag.input.constraint2")}</span>
                  <ExpressionField
                    kind="relation"
                    variables={VARIABLES}
                    value={input.constraint2}
                    placeholder={t("lag.input.constraint2.placeholder")}
                    label={t("lag.input.constraint2")}
                    onChange={(constraint2) => set({ constraint2 })}
                  />
                </>
              )}
              <span className={styles.inputLabel}>{kkt ? t("lag.kkt.input.hint") : t("lag.input.hint")}</span>
            </div>
            {!kkt && (
              <div className={styles.inputGroup}>
                {input.method === "lagrange" && (
                  <>
                    <span className={styles.inputLabel}>{t("lag.input.convention")}</span>
                    <div className={styles.inputRow}>
                      <Segmented<Convention>
                        label={t("lag.input.convention")}
                        value={input.convention}
                        onChange={(convention) => set({ convention })}
                        options={[
                          { value: "plus", label: t("lag.convention.plus") },
                          { value: "minus", label: t("lag.convention.minus") },
                        ]}
                      />
                    </div>
                  </>
                )}
                <Checkbox checked={input.positive} onChange={(positive) => set({ positive })} label={t("lag.input.positive")} />
              </div>
            )}
          </>
        );
      }}
      practice={{ fromExercise }}
    />
  );
}

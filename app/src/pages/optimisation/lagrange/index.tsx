// Multiplicateurs de Lagrange: a function of two or three variables and one equality constraint.
import examples from "../../../../content/fr/examples/lagrange.json";
import { Checkbox, Segmented } from "../../../components/Choice";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Convention = "plus" | "minus";
interface Input {
  f: string;
  constraint: string;
  convention: Convention;
  positive: boolean;
}

// The names the engine accepts: x, y, z, or x1, x2, x3.
const VARIABLES = ["x", "y", "z", "x1", "x2", "x3"];
const EMPTY: Input = { f: "", constraint: "", convention: "plus", positive: true };
const isBlank = (input: Input) => input.f.trim() === "" && input.constraint.trim() === "";
const remember = () => [];

export default function LagrangePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="lagrange"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("lag.action")}
      remember={remember}
      form={({ input, set }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("lag.input.f")}</span>
            <ExpressionField variables={VARIABLES} value={input.f} placeholder={t("lag.input.f.placeholder")} label={t("lag.input.f")} onChange={(f) => set({ f })} />
            <span className={styles.inputLabel}>{t("lag.input.constraint")}</span>
            <ExpressionField
              kind="relation"
              variables={VARIABLES}
              value={input.constraint}
              placeholder={t("lag.input.constraint.placeholder")}
              label={t("lag.input.constraint")}
              onChange={(constraint) => set({ constraint })}
            />
            <span className={styles.inputLabel}>{t("lag.input.hint")}</span>
          </div>
          <div className={styles.inputGroup}>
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
            <Checkbox checked={input.positive} onChange={(positive) => set({ positive })} label={t("lag.input.positive")} />
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

// Dérivation: the rules of the course, the definition for simple functions, the tangent at a point.
import examples from "../../../../content/fr/examples/derivation.json";
import { Checkbox } from "../../../components/Choice";
import { TextField } from "../../../components/Field";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

interface Input {
  f: string;
  a: string;
  definition: boolean;
}

const EMPTY: Input = { f: "", a: "", definition: false };
const isBlank = (input: Input) => input.f.trim() === "";
const remember = () => [];

export default function DerivationPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="derivation"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples}
      actionLabel={t("dr.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <div className={styles.inputGroup}>
          <ExpressionField variables={["x"]} value={input.f} prefix="f(x) =" placeholder={t("dr.input.f.placeholder")} label={t("dr.input.f")} onChange={(f) => set({ f })} />
          <span className={styles.inputLabel}>{t("dr.input.hint")}</span>
          <span className={styles.inputLabel}>{t("dr.input.a")}</span>
          <div className={styles.inputRow}>
            <TextField mono value={input.a} invalid={invalidField === "a"} aria-label={t("dr.input.a")} placeholder={t("dr.input.a.placeholder")} onChange={(a) => set({ a })} />
          </div>
          <Checkbox checked={input.definition} label={t("dr.input.definition")} onChange={(definition) => set({ definition })} />
        </div>
      )}
      practice={{}}
    />
  );
}

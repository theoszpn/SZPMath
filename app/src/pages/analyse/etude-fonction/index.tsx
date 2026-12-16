// Étude de fonction: domain, derivative and its sign, tableau de variations, extrema, curve.
import examples from "../../../../content/fr/examples/etude-fonction.json";
import { ExpressionField } from "../../../components/math/ExpressionField";
import { TextField } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

interface Input {
  f: string;
  from: string;
  to: string;
}

const EMPTY: Input = { f: "", from: "", to: "" };
const isBlank = (input: Input) => input.f.trim() === "";
const remember = () => [];

export default function EtudeFonctionPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="etude-fonction"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples}
      actionLabel={t("ef.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <div className={styles.inputGroup}>
          <ExpressionField variables={["x"]} value={input.f} prefix="f(x) =" placeholder={t("ef.input.f.placeholder")} label={t("ef.input.f")} onChange={(f) => set({ f })} />
          <span className={styles.inputLabel}>{t("ef.input.hint")}</span>
          <span className={styles.inputLabel}>{t("ef.input.interval")}</span>
          <div className={styles.inputRow}>
            <TextField mono value={input.from} invalid={invalidField === "from"} aria-label={t("ef.input.from")} placeholder={t("ef.input.from")} onChange={(from) => set({ from })} />
            <TextField mono value={input.to} invalid={invalidField === "to"} aria-label={t("ef.input.to")} placeholder={t("ef.input.to")} onChange={(to) => set({ to })} />
          </div>
        </div>
      )}
      practice={{}}
    />
  );
}

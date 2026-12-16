// Intégrales (hors programme): a primitive by recognised forms, the definite integral and the area.
import examples from "../../../../content/fr/examples/integrales.json";
import { Segmented } from "../../../components/Choice";
import { TextField } from "../../../components/Field";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

interface Input {
  f: string;
  variable: "x" | "t";
  from: string;
  to: string;
}

const EMPTY: Input = { f: "", variable: "x", from: "", to: "" };
const isBlank = (input: Input) => input.f.trim() === "";
const remember = () => [];

export default function IntegralesPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="integrales"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples}
      actionLabel={t("ig.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <div className={styles.inputGroup}>
          <Segmented<Input["variable"]>
            size="s"
            label={t("ig.input.variable")}
            value={input.variable}
            onChange={(variable) => set({ variable })}
            options={[
              { value: "x", label: "x" },
              { value: "t", label: "t" },
            ]}
          />
          <ExpressionField variables={[input.variable]} value={input.f} prefix={`f(${input.variable}) =`} placeholder={t("ig.input.f.placeholder")} label={t("ig.input.f")} onChange={(f) => set({ f })} />
          <span className={styles.inputLabel}>{t("ig.input.hint")}</span>
          <span className={styles.inputLabel}>{t("ig.input.bounds")}</span>
          <div className={styles.inputRow}>
            <TextField mono value={input.from} invalid={invalidField === "from"} aria-label={t("ig.input.from")} placeholder={t("ig.input.from")} onChange={(from) => set({ from })} />
            <TextField mono value={input.to} invalid={invalidField === "to"} aria-label={t("ig.input.to")} placeholder={t("ig.input.to")} onChange={(to) => set({ to })} />
          </div>
        </div>
      )}
      practice={{}}
    />
  );
}

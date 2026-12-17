// Corrélation et régression linéaire: a table of pairs, the line or the best of four models, a forecast.
import examples from "../../../../content/fr/examples/correlation-regression.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Model = "lineaire" | "meilleur";
interface Input {
  /** One row per individual: x then y. */
  data: string[][];
  model: Model;
  /** The value of x for a forecast; empty for none. */
  predict: string;
}

const MIN_ROWS = 3;
const MAX_ROWS = 20;
const EMPTY: Input = { data: Array.from({ length: 6 }, () => ["", ""]), model: "lineaire", predict: "" };
const isBlank = (input: Input) => input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: input.data }];

export default function CorrelationRegressionPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="correlation-regression"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("cr.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <DataTableField
            field="data"
            label={t("cr.input.data")}
            hint={t("cr.input.data.hint")}
            columns={[
              { key: "x", head: "x_i" },
              { key: "y", head: "y_i" },
            ]}
            rows={input.data}
            onChange={(data) => set({ data })}
            minRows={MIN_ROWS}
            maxRows={MAX_ROWS}
            invalidField={invalidField}
          />
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("cr.input.model")}</span>
            <div className={styles.inputRow}>
              <Segmented<Model>
                label={t("cr.input.model")}
                value={input.model}
                onChange={(model) => set({ model })}
                options={[
                  { value: "lineaire", label: t("cr.input.model.lineaire") },
                  { value: "meilleur", label: t("cr.input.model.meilleur") },
                ]}
              />
            </div>
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("cr.input.predict")}</span>
            <div className={styles.inputRow}>
              <NumberField
                mono
                prefix={<InlineMath latex="x =" />}
                value={input.predict}
                invalid={invalidField === "predict"}
                aria-label={t("cr.input.predict.value")}
                onChange={(predict) => set({ predict })}
              />
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

// Régression simple: a table of pairs, the line of least squares (or a curve reached by a change
// of variable), its quality and a prediction.
import examples from "../../../../content/fr/examples/regression-simple.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Task = "droite" | "linearisable";
type Model = "exponentiel" | "puissance" | "logarithmique";
type Divisor = "n" | "n-1";
interface Input {
  task: Task;
  model: Model;
  /** One row per observation: x then y. */
  data: string[][];
  divisor: Divisor;
  /** The value of x for a prediction; empty for none. */
  predict: string;
}

const MIN_ROWS = 3;
const MAX_ROWS = 15;
const EMPTY: Input = { task: "droite", model: "exponentiel", data: Array.from({ length: 6 }, () => ["", ""]), divisor: "n", predict: "" };
const isBlank = (input: Input) => input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: input.data }];

export default function RegressionSimplePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="regression-simple"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("rs.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("rs.input.task")}</span>
            <div className={styles.inputRow}>
              <Segmented<Task>
                label={t("rs.input.task")}
                value={input.task}
                onChange={(task) => set({ task })}
                options={[
                  { value: "droite", label: t("rs.input.task.droite") },
                  { value: "linearisable", label: t("rs.input.task.linearisable") },
                ]}
              />
            </div>
          </div>
          {input.task === "linearisable" && (
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("rs.input.model")}</span>
              <div className={styles.inputRow}>
                <Segmented<Model>
                  label={t("rs.input.model")}
                  value={input.model}
                  onChange={(model) => set({ model })}
                  options={[
                    { value: "exponentiel", label: t("rs.input.model.exponentiel") },
                    { value: "puissance", label: t("rs.input.model.puissance") },
                    { value: "logarithmique", label: t("rs.input.model.logarithmique") },
                  ]}
                />
              </div>
            </div>
          )}
          <DataTableField
            field="data"
            label={t("rs.input.data")}
            hint={t("rs.input.data.hint")}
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
            <span className={styles.inputLabel}>{t("rs.input.divisor")}</span>
            <div className={styles.inputRow}>
              <Segmented<Divisor>
                label={t("rs.input.divisor")}
                value={input.divisor}
                onChange={(divisor) => set({ divisor })}
                options={[
                  { value: "n", label: t("rs.input.divisor.n") },
                  { value: "n-1", label: t("rs.input.divisor.n-1") },
                ]}
              />
            </div>
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("rs.input.predict")}</span>
            <div className={styles.inputRow}>
              <NumberField
                mono
                prefix={<InlineMath latex="x =" />}
                value={input.predict}
                invalid={invalidField === "predict"}
                aria-label={t("rs.input.predict.value")}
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

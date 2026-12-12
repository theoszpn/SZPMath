// Régression logistique: the coefficients of a model and a table of observations with their real
// classes; probabilities, classes, confusion matrix, log-loss and decision boundary.
import examples from "../../../../content/fr/examples/regression-logistique.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Count = "1" | "2" | "3";
interface Input {
  variables: number;
  /** β0 then one coefficient per variable. */
  coefficients: string[];
  /** One row per observation: the explanatory variables, then the real class. */
  data: string[][];
  threshold: string;
  /** A new observation; all empty for none. */
  predict: string[];
}

const MIN_ROWS = 2;
const MAX_ROWS = 20;
const blankRows = (variables: number, rows = 5) => Array.from({ length: rows }, () => Array.from({ length: variables + 1 }, () => ""));
const EMPTY: Input = { variables: 1, coefficients: ["", ""], data: blankRows(1), threshold: "0,5", predict: [""] };
const isBlank = (input: Input) => input.coefficients.every((c) => c.trim() === "") && input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: input.data }];
const names = (variables: number) => (variables === 1 ? ["x"] : Array.from({ length: variables }, (_, j) => `x_${j + 1}`));
const heads = (variables: number) => (variables === 1 ? ["x_i"] : Array.from({ length: variables }, (_, j) => `x_{i${j + 1}}`));
const fit = (values: string[], length: number) => Array.from({ length }, (_, j) => values[j] ?? "");

/** Changes the number of variables: the class stays the last column, the others are kept from the left. */
function resize(input: Input, variables: number): Input {
  const data = input.data.map((row) => [...Array.from({ length: variables }, (_, j) => (j < input.variables ? (row[j] ?? "") : "")), row[input.variables] ?? ""]);
  return { ...input, variables, data, coefficients: fit(input.coefficients, variables + 1), predict: fit(input.predict, variables) };
}

export default function RegressionLogistiquePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="regression-logistique"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("rl.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("rl.input.variables")}</span>
            <div className={styles.inputRow}>
              <Segmented<Count>
                label={t("rl.input.variables")}
                value={String(input.variables) as Count}
                onChange={(count) => set(resize(input, Number(count)))}
                options={[
                  { value: "1", label: "1" },
                  { value: "2", label: "2" },
                  { value: "3", label: "3" },
                ]}
              />
            </div>
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("rl.input.coefficients")}</span>
            <div className={styles.inputRow}>
              {fit(input.coefficients, input.variables + 1).map((value, j) => (
                <NumberField
                  key={j}
                  mono
                  prefix={<InlineMath latex={`\\beta_${j} =`} />}
                  value={value}
                  invalid={invalidField === `coefficients.${j}`}
                  aria-label={t("rl.input.coefficient", { index: String(j) })}
                  onChange={(next) => set({ coefficients: fit(input.coefficients, input.variables + 1).map((previous, i) => (i === j ? next : previous)) })}
                />
              ))}
            </div>
          </div>
          <DataTableField
            field="data"
            label={t("rl.input.data")}
            hint={t("rl.input.data.hint")}
            columns={[...heads(input.variables).map((head, j) => ({ key: `x${j}`, head })), { key: "y", head: "y_i" }]}
            rows={input.data}
            onChange={(data) => set({ data })}
            minRows={MIN_ROWS}
            maxRows={MAX_ROWS}
            invalidField={invalidField}
          />
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("rl.input.threshold")}</span>
            <div className={styles.inputRow}>
              <NumberField
                mono
                prefix={<InlineMath latex="s =" />}
                value={input.threshold}
                invalid={invalidField === "threshold"}
                aria-label={t("rl.input.threshold")}
                onChange={(threshold) => set({ threshold })}
              />
            </div>
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("rl.input.predict")}</span>
            <div className={styles.inputRow}>
              {names(input.variables).map((name, j) => (
                <NumberField
                  key={name}
                  mono
                  prefix={<InlineMath latex={`${name} =`} />}
                  value={input.predict[j] ?? ""}
                  invalid={invalidField === `predict.${j}`}
                  aria-label={t("rl.input.predict.value", { name: name.replace("_", "") })}
                  onChange={(value) => set({ predict: fit(input.predict, input.variables).map((previous, i) => (i === j ? value : previous)) })}
                />
              ))}
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

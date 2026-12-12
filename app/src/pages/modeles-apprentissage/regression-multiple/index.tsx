// Régression multiple: a table of observations, the model estimated by the matrix method and
// evaluated. The model page of the Modèles d'apprentissage module.
import examples from "../../../../content/fr/examples/regression-multiple.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Count = "1" | "2" | "3";
type Divisor = "n" | "n-1";
interface Input {
  variables: number;
  /** One row per observation: the explanatory variables, then y. */
  data: string[][];
  divisor: Divisor;
  /** Values of the explanatory variables for a prediction; all empty for none. */
  predict: string[];
}

const MIN_ROWS = 3;
const MAX_ROWS = 12;
const blankRows = (variables: number, rows = 6) => Array.from({ length: rows }, () => Array.from({ length: variables + 1 }, () => ""));
const EMPTY: Input = { variables: 2, data: blankRows(2), divisor: "n", predict: ["", ""] };
const isBlank = (input: Input) => input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: input.data }];
const names = (variables: number) => (variables === 1 ? ["x"] : Array.from({ length: variables }, (_, j) => `x_${j + 1}`));
const heads = (variables: number) => (variables === 1 ? ["x_i"] : Array.from({ length: variables }, (_, j) => `x_{i${j + 1}}`));

/** Changes the number of explanatory variables: y stays the last column, the other columns are kept from the left. */
function resize(input: Input, variables: number): Input {
  const data = input.data.map((row) => [...Array.from({ length: variables }, (_, j) => (j < input.variables ? (row[j] ?? "") : "")), row[input.variables] ?? ""]);
  return { ...input, variables, data, predict: Array.from({ length: variables }, (_, j) => input.predict[j] ?? "") };
}

export default function RegressionMultiplePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="regression-multiple"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("rm.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("rm.input.variables")}</span>
            <div className={styles.inputRow}>
              <Segmented<Count>
                label={t("rm.input.variables")}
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
          <DataTableField
            field="data"
            label={t("rm.input.data")}
            hint={t("rm.input.data.hint")}
            columns={[...heads(input.variables).map((head, j) => ({ key: `x${j}`, head })), { key: "y", head: "y_i" }]}
            rows={input.data}
            onChange={(data) => set({ data })}
            minRows={MIN_ROWS}
            maxRows={MAX_ROWS}
            invalidField={invalidField}
          />
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("rm.input.divisor")}</span>
            <div className={styles.inputRow}>
              <Segmented<Divisor>
                label={t("rm.input.divisor")}
                value={input.divisor}
                onChange={(divisor) => set({ divisor })}
                options={[
                  { value: "n", label: t("rm.input.divisor.n") },
                  { value: "n-1", label: t("rm.input.divisor.n-1") },
                ]}
              />
            </div>
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("rm.input.predict")}</span>
            <div className={styles.inputRow}>
              {names(input.variables).map((name, j) => (
                <NumberField
                  key={name}
                  mono
                  prefix={<InlineMath latex={`${name} =`} />}
                  value={input.predict[j] ?? ""}
                  invalid={invalidField === `predict.${j}`}
                  aria-label={t("rm.input.predict.value", { name: name.replace("_", "") })}
                  onChange={(value) => set({ predict: input.predict.map((previous, i) => (i === j ? value : previous)) })}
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

// Inférence sur la régression (bonus): a data table; standard errors, Student and Fisher tests,
// and the normality of the residuals.
import examples from "../../../../content/fr/examples/inference-regression.json";
import { Segmented } from "../../../components/Choice";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Count = "1" | "2" | "3";
interface Input {
  variables: number;
  /** One row per observation: the explanatory variables, then y. */
  data: string[][];
}

const MIN_ROWS = 3;
const MAX_ROWS = 15;
const blankRows = (variables: number, rows = 6) => Array.from({ length: rows }, () => Array.from({ length: variables + 1 }, () => ""));
const EMPTY: Input = { variables: 1, data: blankRows(1) };
const isBlank = (input: Input) => input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: input.data }];
const heads = (variables: number) => (variables === 1 ? ["x_i"] : Array.from({ length: variables }, (_, j) => `x_{i${j + 1}}`));

function resize(input: Input, variables: number): Input {
  const data = input.data.map((row) => [...Array.from({ length: variables }, (_, j) => (j < input.variables ? (row[j] ?? "") : "")), row[input.variables] ?? ""]);
  return { variables, data };
}

export default function InferenceRegressionPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="inference-regression"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("ir.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("ir.input.variables")}</span>
            <div className={styles.inputRow}>
              <Segmented<Count>
                label={t("ir.input.variables")}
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
            label={t("ir.input.data")}
            hint={t("ir.input.data.hint")}
            columns={[...heads(input.variables).map((head, j) => ({ key: `x${j}`, head })), { key: "y", head: "y_i" }]}
            rows={input.data}
            onChange={(data) => set({ data })}
            minRows={MIN_ROWS}
            maxRows={MAX_ROWS}
            invalidField={invalidField}
          />
        </>
      )}
      practice={{}}
    />
  );
}

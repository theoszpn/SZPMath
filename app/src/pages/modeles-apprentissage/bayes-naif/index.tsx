// Classification bayésienne naïve (bonus): a training table with words and numbers, the class
// last, and an observation to classify.
import examples from "../../../../content/fr/examples/bayes-naif.json";
import { Segmented } from "../../../components/Choice";
import { TextField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Count = "1" | "2" | "3";
type Kind = "qualitative" | "quantitative";
type Divisor = "n" | "n-1";
interface Column {
  name: string;
  kind: Kind;
}
interface Input {
  columns: Column[];
  /** One row per observation: a value per variable, then the class. */
  data: string[][];
  observation: string[];
  divisor: Divisor;
}

const MIN_ROWS = 4;
const MAX_ROWS = 30;
const blankRows = (variables: number, rows = 6) => Array.from({ length: rows }, () => Array.from({ length: variables + 1 }, () => ""));
const EMPTY: Input = { columns: [{ name: "", kind: "qualitative" }], data: blankRows(1), observation: [""], divisor: "n-1" };
const isBlank = (input: Input) => input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: input.data }];
const fit = (values: string[], length: number) => Array.from({ length }, (_, j) => values[j] ?? "");

/** Changes the number of variables: the class stays the last column. */
function resize(input: Input, count: number): Input {
  const before = input.columns.length;
  const data = input.data.map((row) => [...Array.from({ length: count }, (_, j) => (j < before ? (row[j] ?? "") : "")), row[before] ?? ""]);
  const columns = Array.from({ length: count }, (_, j) => input.columns[j] ?? { name: "", kind: "qualitative" as Kind });
  return { ...input, columns, data, observation: fit(input.observation, count) };
}

export default function BayesNaifPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="bayes-naif"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("bn.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const setColumn = (index: number, column: Column) => set({ columns: input.columns.map((previous, j) => (j === index ? column : previous)) });
        return (
          <>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("bn.input.variables")}</span>
              <div className={styles.inputRow}>
                <Segmented<Count>
                  label={t("bn.input.variables")}
                  value={String(input.columns.length) as Count}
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
              <span className={styles.inputLabel}>{t("bn.input.columns")}</span>
              {input.columns.map((column, j) => (
                <div key={j} className={styles.inputRow}>
                  <TextField
                    prefix={<InlineMath latex={`X_${j + 1}`} />}
                    value={column.name}
                    placeholder={t("bn.input.name.placeholder")}
                    invalid={invalidField === `columns.${j}.name`}
                    aria-label={t("bn.input.name", { index: String(j + 1) })}
                    onChange={(name) => setColumn(j, { ...column, name })}
                  />
                  <Segmented<Kind>
                    label={t("bn.input.kind", { index: String(j + 1) })}
                    value={column.kind}
                    onChange={(kind) => setColumn(j, { ...column, kind })}
                    options={[
                      { value: "qualitative", label: t("bn.input.kind.qualitative") },
                      { value: "quantitative", label: t("bn.input.kind.quantitative") },
                    ]}
                  />
                </div>
              ))}
            </div>
            <DataTableField
              field="data"
              free
              label={t("bn.input.data")}
              hint={t("bn.input.data.hint")}
              columns={[...input.columns.map((_, j) => ({ key: `x${j}`, head: `X_${j + 1}` })), { key: "y", head: "Y" }]}
              rows={input.data}
              onChange={(data) => set({ data })}
              minRows={MIN_ROWS}
              maxRows={MAX_ROWS}
              invalidField={invalidField}
            />
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("bn.input.observation")}</span>
              <div className={styles.inputRow}>
                {input.columns.map((_, j) => (
                  <TextField
                    key={j}
                    prefix={<InlineMath latex={`X_${j + 1} =`} />}
                    value={input.observation[j] ?? ""}
                    invalid={invalidField === `observation.${j}`}
                    aria-label={t("bn.input.observation.value", { index: String(j + 1) })}
                    onChange={(value) => set({ observation: fit(input.observation, input.columns.length).map((previous, i) => (i === j ? value : previous)) })}
                  />
                ))}
              </div>
            </div>
            {input.columns.some((column) => column.kind === "quantitative") && (
              <div className={styles.inputGroup}>
                <span className={styles.inputLabel}>{t("bn.input.divisor")}</span>
                <div className={styles.inputRow}>
                  <Segmented<Divisor>
                    label={t("bn.input.divisor")}
                    value={input.divisor}
                    onChange={(divisor) => set({ divisor })}
                    options={[
                      { value: "n-1", label: t("bn.input.divisor.n-1") },
                      { value: "n", label: t("bn.input.divisor.n") },
                    ]}
                  />
                </div>
              </div>
            )}
          </>
        );
      }}
      practice={{}}
    />
  );
}

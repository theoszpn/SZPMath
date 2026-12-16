// Arbres de décision (bonus): one or two separations given by their class counts, or a table of
// numbers with a class from which a small tree is built.
import examples from "../../../../content/fr/examples/arbres-decision.json";
import { Segmented } from "../../../components/Choice";
import { NumberField, TextField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Task = "separation" | "arbre";
type Criterion = "gini" | "entropie";
type Count = "2" | "3";
type Variables = "1" | "2";
interface Input {
  task: Task;
  criterion: Criterion;
  /** Counts per class of the node, then of the two children of each separation. */
  parent: string[];
  children: string[][];
  second: string[][];
  variables: number;
  /** One row per observation: the values, then the class. */
  data: string[][];
  observation: string[];
}

const MIN_ROWS = 4;
const MAX_ROWS = 12;
const blank = (length: number) => Array.from({ length }, () => "");
const blankRows = (variables: number, rows = 6) => Array.from({ length: rows }, () => blank(variables + 1));
const EMPTY: Input = { task: "separation", criterion: "gini", parent: blank(2), children: [blank(2), blank(2)], second: [blank(2), blank(2)], variables: 1, data: blankRows(1), observation: [""] };
const fit = (values: string[] | undefined, length: number) => Array.from({ length }, (_, j) => values?.[j] ?? "");
const isBlank = (input: Input) =>
  input.task === "separation" ? input.parent.every((c) => c.trim() === "") : input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => (input.task === "arbre" ? [{ type: "table" as const, value: input.data }] : []);

function withClasses(input: Input, size: number): Input {
  const sides = (split: string[][] | undefined) => [fit(split?.[0], size), fit(split?.[1], size)];
  return { ...input, parent: fit(input.parent, size), children: sides(input.children), second: sides(input.second) };
}

function withVariables(input: Input, variables: number): Input {
  const before = input.variables ?? 1;
  const data = (input.data ?? blankRows(1)).map((row) => [...Array.from({ length: variables }, (_, j) => (j < before ? (row[j] ?? "") : "")), row[before] ?? ""]);
  return { ...input, variables, data, observation: fit(input.observation, variables) };
}

export default function ArbresDecisionPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="arbres-decision"
      initial={EMPTY}
      isBlank={isBlank}
      // Each example gives only the fields of its task.
      examples={examples as unknown as { id: string; name: string; input: Input }[]}
      actionLabel={t("ad.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        // An example or an exercise gives only the fields of its task.
        const size = input.parent?.length || 2;
        const variables = input.variables ?? 1;
        const counts = (values: string[] | undefined, node: string, name: string, change: (next: string[]) => void) => (
          <div className={styles.inputRow}>
            {fit(values, size).map((value, k) => (
              <NumberField
                key={k}
                mono
                prefix={<InlineMath latex={`n_${k + 1} =`} />}
                value={value}
                invalid={invalidField === `${name}.${k}`}
                aria-label={t("ad.input.count", { k: String(k + 1), node: t(`ad.input.count.${node}`) })}
                onChange={(next) => change(fit(values, size).map((previous, i) => (i === k ? next : previous)))}
              />
            ))}
          </div>
        );
        const split = (name: "children" | "second") => (
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t(`ad.input.${name}`)}</span>
            {[0, 1].map((i) => (
              <div key={i}>
                {counts(input[name]?.[i], `${name}.${i}`, `${name}.${i}`, (next) => {
                  const sides = [fit(input[name]?.[0], size), fit(input[name]?.[1], size)];
                  sides[i] = next;
                  set({ [name]: sides });
                })}
              </div>
            ))}
          </div>
        );
        return (
          <>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("ad.input.task")}</span>
              <div className={styles.inputRow}>
                <Segmented<Task>
                  label={t("ad.input.task")}
                  value={input.task}
                  onChange={(task) => set({ ...withVariables(withClasses(input, size), variables), task })}
                  options={[
                    { value: "separation", label: t("ad.input.task.separation") },
                    { value: "arbre", label: t("ad.input.task.arbre") },
                  ]}
                />
              </div>
            </div>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("ad.input.criterion")}</span>
              <div className={styles.inputRow}>
                <Segmented<Criterion>
                  label={t("ad.input.criterion")}
                  value={input.criterion}
                  onChange={(criterion) => set({ criterion })}
                  options={[
                    { value: "gini", label: t("ad.input.criterion.gini") },
                    { value: "entropie", label: t("ad.input.criterion.entropie") },
                  ]}
                />
              </div>
            </div>
            {input.task === "separation" ? (
              <>
                <div className={styles.inputGroup}>
                  <span className={styles.inputLabel}>{t("ad.input.classes")}</span>
                  <div className={styles.inputRow}>
                    <Segmented<Count>
                      label={t("ad.input.classes")}
                      value={String(size) as Count}
                      onChange={(count) => set(withClasses(input, Number(count)))}
                      options={[
                        { value: "2", label: "2" },
                        { value: "3", label: "3" },
                      ]}
                    />
                  </div>
                </div>
                <div className={styles.inputGroup}>
                  <span className={styles.inputLabel}>{t("ad.input.parent")}</span>
                  {counts(input.parent, "parent", "parent", (parent) => set({ parent }))}
                </div>
                {split("children")}
                {split("second")}
              </>
            ) : (
              <>
                <div className={styles.inputGroup}>
                  <span className={styles.inputLabel}>{t("ad.input.variables")}</span>
                  <div className={styles.inputRow}>
                    <Segmented<Variables>
                      label={t("ad.input.variables")}
                      value={String(variables) as Variables}
                      onChange={(count) => set(withVariables(input, Number(count)))}
                      options={[
                        { value: "1", label: "1" },
                        { value: "2", label: "2" },
                      ]}
                    />
                  </div>
                </div>
                <DataTableField
                  field="data"
                  free
                  label={t("ad.input.data")}
                  hint={t("ad.input.data.hint")}
                  columns={[...Array.from({ length: variables }, (_, j) => ({ key: `x${j}`, head: variables === 1 ? "x_i" : `x_{i${j + 1}}` })), { key: "y", head: "Y" }]}
                  rows={input.data ?? blankRows(variables)}
                  onChange={(data) => set({ data })}
                  minRows={MIN_ROWS}
                  maxRows={MAX_ROWS}
                  invalidField={invalidField}
                />
                <div className={styles.inputGroup}>
                  <span className={styles.inputLabel}>{t("ad.input.observation")}</span>
                  <div className={styles.inputRow}>
                    {Array.from({ length: variables }, (_, j) => (
                      <TextField
                        key={j}
                        mono
                        inputMode="decimal"
                        prefix={<InlineMath latex={variables === 1 ? "x =" : `x_${j + 1} =`} />}
                        value={input.observation?.[j] ?? ""}
                        invalid={invalidField === `observation.${j}`}
                        aria-label={t("ad.input.observation.value", { index: String(j + 1) })}
                        onChange={(value) => set({ observation: fit(input.observation, variables).map((previous, i) => (i === j ? value : previous)) })}
                      />
                    ))}
                  </div>
                </div>
              </>
            )}
          </>
        );
      }}
      practice={{}}
    />
  );
}

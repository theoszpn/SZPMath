// Familles de vecteurs: up to five vectors of R^n typed as columns, and the question asked about them.
import examples from "../../../../content/fr/examples/familles-vecteurs.json";
import { Select } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { MatrixField } from "../../MatrixField";
import { SolverPage } from "../../SolverPage";

type Task = "libre" | "generatrice" | "base" | "rang" | "combinaison";
const TASKS: Task[] = ["libre", "generatrice", "base", "rang", "combinaison"];

interface Input {
  /** n rows, k columns: each column is a vector. */
  vectors: string[][];
  task: Task;
  /** The vector w of the task "combinaison": one entry per row of `vectors`. */
  target?: string[];
}

const blanks = (n: number) => Array.from({ length: n }, () => "");
const EMPTY: Input = { vectors: Array.from({ length: 3 }, () => ["", "", ""]), task: "libre", target: blanks(3) };
const isBlank = (input: Input) => input.vectors.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "matrix" as const, value: input.vectors }];
const heads = (cols: number) => Array.from({ length: cols }, (_, j) => `u_{${j + 1}}`);
/** The target always has one entry per coordinate of the vectors. */
const targetOf = (input: Input) => Array.from({ length: input.vectors.length }, (_, i) => input.target?.[i] ?? "");

export default function FamillesVecteursPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="familles-vecteurs"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("familles.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("familles.input.task")}</span>
            <Select<Task>
              label={t("familles.input.task")}
              value={input.task}
              onChange={(task) => set({ task, target: targetOf(input) })}
              options={TASKS.map((task) => ({ value: task, label: t(`familles.task.${task}`) }))}
            />
          </div>
          <MatrixField
            field="vectors"
            label={t("familles.input.vectors")}
            value={input.vectors}
            onChange={(vectors) => set({ vectors, target: Array.from({ length: vectors.length }, (_, i) => input.target?.[i] ?? "") })}
            colHeads={heads(input.vectors[0]?.length ?? 0)}
            minRows={1}
            maxRows={5}
            minCols={1}
            maxCols={5}
            invalidField={invalidField}
          />
          {input.task === "combinaison" && (
            <MatrixField
              field="target"
              label={t("familles.input.target")}
              value={targetOf(input).map((cell) => [cell])}
              onChange={(rows) => set({ target: rows.map((row) => row[0] ?? "") })}
              resizable={false}
              minCols={1}
              maxCols={1}
              invalidField={invalidField}
            />
          )}
        </>
      )}
      practice={{}}
    />
  );
}

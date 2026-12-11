// Applications linéaires: a linear map given by its matrix, and a task (image of a vector, kernel and image, change of basis).
import examples from "../../../../content/fr/examples/applications-lineaires.json";
import { Segmented } from "../../../components/Choice";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { MatrixField } from "../../MatrixField";
import { SolverPage } from "../../SolverPage";

type Task = "image-vecteur" | "noyau-image" | "changement-base";

interface Input {
  task: Task;
  matrix: string[][];
  /** Coordinates of u, as many as A has columns (task: image of a vector). */
  vector: string[];
  /** The new basis as the columns of P, of the size of A (task: change of basis). */
  basis: string[][];
}

const TASKS: Task[] = ["image-vecteur", "noyau-image", "changement-base"];
const MAX_SIZE = 4;
const MAX_BASIS = 3;

const grid = (source: string[][] | undefined, rows: number, cols: number): string[][] =>
  Array.from({ length: rows }, (_, r) => Array.from({ length: cols }, (_, c) => source?.[r]?.[c] ?? ""));
const column = (source: string[] | undefined, rows: number): string[] => Array.from({ length: rows }, (_, r) => source?.[r] ?? "");
const columns = (matrix: string[][]) => matrix[0]?.length ?? 1;
const clamp = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value));

const EMPTY: Input = { task: "noyau-image", matrix: grid(undefined, 3, 3), vector: column(undefined, 3), basis: grid(undefined, 3, 3) };
const isBlank = (input: Input) => input.matrix.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "matrix" as const, value: input.matrix }];

/** The input with u and P brought back to the size of A, as the engine expects them. */
function consistent(input: Input): Input {
  const n = columns(input.matrix);
  return { ...input, vector: column(input.vector, n), basis: grid(input.basis, n, n) };
}

export default function ApplicationsLineairesPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="applications-lineaires"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as unknown as { id: string; name: string; input: Input }[]}
      actionLabel={t("applin.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const n = columns(input.matrix);
        const endomorphism = input.task === "changement-base";
        const changeTask = (task: Task) => {
          if (task !== "changement-base") return set({ task });
          // A change of basis needs a square matrix of order 2 or 3.
          const order = clamp(Math.min(input.matrix.length, n), 2, MAX_BASIS);
          set({ task, matrix: grid(input.matrix, order, order), vector: column(input.vector, order), basis: grid(input.basis, order, order) });
        };
        return (
          <>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("applin.input.task")}</span>
              <Segmented<Task> label={t("applin.input.task")} value={input.task} onChange={changeTask} options={TASKS.map((value) => ({ value, label: t(`applin.task.${value}`) }))} />
            </div>
            <MatrixField
              field="matrix"
              label={t("applin.input.matrix")}
              value={input.matrix}
              onChange={(matrix) => set(consistent({ ...input, matrix }))}
              square={endomorphism}
              minRows={endomorphism ? 2 : 1}
              minCols={1}
              maxRows={endomorphism ? MAX_BASIS : MAX_SIZE}
              maxCols={endomorphism ? MAX_BASIS : MAX_SIZE}
              invalidField={invalidField}
            />
            {input.task === "image-vecteur" && (
              <MatrixField
                field="vector"
                label={t("applin.input.vector")}
                value={column(input.vector, n).map((cell) => [cell])}
                onChange={(rows) => set({ vector: column(rows.map((row) => row[0] ?? ""), n) })}
                resizable={false}
                minCols={1}
                maxCols={1}
                maxRows={MAX_SIZE}
                invalidField={invalidField}
              />
            )}
            {endomorphism && (
              <MatrixField
                field="basis"
                label={t("applin.input.basis")}
                value={grid(input.basis, n, n)}
                onChange={(basis) => set({ basis: grid(basis, n, n) })}
                resizable={false}
                square
                maxRows={MAX_BASIS}
                maxCols={MAX_BASIS}
                invalidField={invalidField}
              />
            )}
          </>
        );
      }}
      practice={{
        // A generated exercise carries only what its task uses.
        fromExercise: (exercise, current) => consistent({ ...EMPTY, ...current, ...(exercise as Partial<Input>) }),
      }}
    />
  );
}

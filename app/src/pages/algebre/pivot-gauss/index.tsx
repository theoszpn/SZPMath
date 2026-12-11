// Pivot de Gauss: the template page. A page gives its fields, its examples and, for practice,
// its guide; the shared skeleton does the rest, and everything mathematical comes from the
// engine as a trace.
import examples from "../../../../content/fr/examples/pivot-gauss.json";
import { Segmented } from "../../../components/Choice";
import { Tag } from "../../../components/Surface";
import type { PageEntry } from "../../../curriculum/registry";
import type { SystemBlock } from "../../../engine/protocol";
import { t } from "../../../i18n";
import { useStore, type SystemDisplay } from "../../../state/store";
import styles from "../../../trace/Trace.module.css";
import { MatrixField } from "../../MatrixField";
import { SolverPage } from "../../SolverPage";
import { RowOperationGuide } from "./RowOperationGuide";

const SOLVER = "pivot-gauss";
type Method = "gauss" | "gauss-jordan";
interface Input {
  matrix: string[][];
  method: Method;
}

const EMPTY: Input = { matrix: Array.from({ length: 3 }, () => ["", "", "", ""]), method: "gauss" };
const heads = (unknowns: number) => [...Array.from({ length: unknowns }, (_, j) => `x_{${j + 1}}`), "b"];
const isBlank = (input: Input) => input.matrix.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "matrix" as const, value: input.matrix }];
const system = (matrix: string[][]) => ({ rows: matrix.length, cols: matrix[0]?.length ?? 0, augmented: 1, colHeads: heads((matrix[0]?.length ?? 2) - 1) });

export default function PivotGaussPage({ page }: { page: PageEntry }) {
  const display = useStore((s) => s.systemDisplay);
  const setStore = useStore((s) => s.set);
  return (
    <SolverPage<Input>
      page={page}
      solver={SOLVER}
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples}
      actionLabel={t("gauss.action.solve")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <MatrixField
            field="matrix"
            label={t("gauss.input.system")}
            value={input.matrix}
            onChange={(matrix) => set({ matrix })}
            augmented={1}
            colHeads={heads((input.matrix[0]?.length ?? 2) - 1)}
            maxRows={6}
            maxCols={7}
            invalidField={invalidField}
          />
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("gauss.input.method")}</span>
            <div className={styles.inputRow}>
              <Segmented<Method>
                label={t("gauss.input.method")}
                value={input.method}
                onChange={(method) => set({ method })}
                options={[
                  { value: "gauss", label: t("gauss.method.gauss") },
                  { value: "gauss-jordan", label: t("gauss.method.gauss-jordan") },
                ]}
              />
              {input.method === "gauss-jordan" && <Tag tone="note">{t("label.hors-programme")}</Tag>}
            </div>
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("display.label")}</span>
            <div className={styles.inputRow}>
              <Segmented<SystemDisplay>
                size="s"
                label={t("display.label")}
                value={display}
                onChange={(value) => setStore({ systemDisplay: value })}
                options={[
                  { value: "matrix", label: t("display.matrix") },
                  { value: "brace", label: t("display.brace") },
                ]}
              />
            </div>
          </div>
        </>
      )}
      practice={{
        context: (trace) => ({ matrix: trace.input["matrix"] }),
        matrixShape: (trace) => system(trace.input["matrix"] as string[][]),
        fromExercise: (exercise) => ({ ...(exercise as Input), method: "gauss" }),
        guide: ({ question, onSolved }, trace) => {
          const start = trace.intro.find((block): block is SystemBlock => block.type === "system");
          if (question.kind !== "gauss.echelon" || !start) return undefined;
          return <RowOperationGuide page={SOLVER} initial={{ rows: trace.input["matrix"] as string[][], latex: start.matrix.rows }} colHeads={start.matrix.colHeads} onSolved={onSolved} />;
        },
      }}
    />
  );
}

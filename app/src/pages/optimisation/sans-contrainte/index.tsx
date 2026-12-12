// Optimisation sans contrainte: the extrema of a function of two variables, or of one.
import examples from "../../../../content/fr/examples/sans-contrainte.json";
import { Segmented } from "../../../components/Choice";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Task = "two" | "one";
interface Input {
  task: Task;
  f: string;
}

// The names the engine accepts: x and y, or x1 and x2; any one of them for one variable.
const VARIABLES = ["x", "y", "z", "x1", "x2", "x3"];
const EMPTY: Input = { task: "two", f: "" };
const isBlank = (input: Input) => input.f.trim() === "";
const remember = () => [];
// A generated exercise offers a function for each of the two tasks.
const fromExercise = (exercise: unknown, current: Input): Input => {
  const { f, single } = exercise as { f: string; single: string };
  return { task: current.task, f: current.task === "one" ? single : f };
};

export default function SansContraintePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="sans-contrainte"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("sc.action")}
      remember={remember}
      form={({ input, set }) => (
        <div className={styles.inputGroup}>
          <span className={styles.inputLabel}>{t("sc.input.task")}</span>
          <div className={styles.inputRow}>
            <Segmented<Task>
              label={t("sc.input.task")}
              value={input.task}
              onChange={(task) => set({ task })}
              options={[
                { value: "two", label: t("sc.task.two") },
                { value: "one", label: t("sc.task.one") },
              ]}
            />
          </div>
          <ExpressionField
            variables={VARIABLES}
            value={input.f}
            prefix={input.task === "two" ? "f(x, y) =" : "f(x) ="}
            placeholder={t(input.task === "two" ? "sc.input.f.placeholder.two" : "sc.input.f.placeholder.one")}
            label={t("sc.input.f")}
            onChange={(f) => set({ f })}
          />
          <span className={styles.inputLabel}>{t(input.task === "two" ? "sc.input.hint.two" : "sc.input.hint.one")}</span>
        </div>
      )}
      practice={{ fromExercise }}
    />
  );
}

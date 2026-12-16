// Points critiques in two or three variables, and the extrema on a rectangle.
import examples from "../../../../content/fr/examples/points-critiques.json";
import { Segmented } from "../../../components/Choice";
import { Field, TextField } from "../../../components/Field";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Task = "two" | "three" | "rectangle";
interface Input {
  task: Task;
  f: string;
  x0: string;
  x1: string;
  y0: string;
  y1: string;
}

const EMPTY: Input = { task: "two", f: "", x0: "", x1: "", y0: "", y1: "" };
const isBlank = (input: Input) => input.f.trim() === "";
const remember = () => [];
// A generated exercise carries a function for each question.
const fromExercise = (exercise: unknown, current: Input): Input => {
  const data = exercise as { f: string; three: string; rectangle: Partial<Input> };
  const own = current.task === "rectangle" ? data.rectangle : { f: current.task === "three" ? data.three : data.f };
  return { ...EMPTY, ...own, task: current.task };
};

export default function PointsCritiquesPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="points-critiques"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("pc.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const three = input.task === "three";
        const bound = (name: "x0" | "x1" | "y0" | "y1") => (
          <Field label={t(`pc.input.${name}`)}>
            <TextField mono value={input[name]} invalid={invalidField === name} aria-label={t(`pc.input.${name}`)} onChange={(value) => set({ [name]: value })} />
          </Field>
        );
        return (
          <div className={styles.inputGroup}>
            <div className={styles.inputRow}>
              <Segmented<Task>
                label={t("pc.input.task")}
                value={input.task}
                onChange={(task) => set({ task })}
                options={(["two", "three", "rectangle"] as const).map((value) => ({ value, label: t(`pc.task.${value}`) }))}
              />
            </div>
            <ExpressionField variables={three ? ["x", "y", "z"] : ["x", "y"]} value={input.f} prefix={three ? "f(x, y, z) =" : "f(x, y) ="} label={t("pc.input.f")} onChange={(f) => set({ f })} />
            <span className={styles.inputLabel}>{t("pc.input.hint")}</span>
            {input.task === "rectangle" && (
              <>
                <span className={styles.inputLabel}>{t("pc.input.box")}</span>
                <div className={styles.inputRow}>
                  {bound("x0")}
                  {bound("x1")}
                </div>
                <div className={styles.inputRow}>
                  {bound("y0")}
                  {bound("y1")}
                </div>
              </>
            )}
          </div>
        );
      }}
      practice={{ fromExercise }}
    />
  );
}

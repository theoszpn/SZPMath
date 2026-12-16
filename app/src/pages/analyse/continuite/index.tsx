// Continuité: a function by pieces, an expression on its domain, or the intermediate value theorem.
import examples from "../../../../content/fr/examples/continuite.json";
import { Segmented } from "../../../components/Choice";
import { Field, Select, TextField } from "../../../components/Field";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Task = "pieces" | "expression" | "tvi";
type Owner = "left" | "right" | "value";
interface Input {
  task: Task;
  count: number;
  f1: string;
  f2: string;
  f3: string;
  a1: string;
  at1: Owner;
  v1: string;
  a2: string;
  at2: Owner;
  v2: string;
  f: string;
  lo: string;
  hi: string;
  k: string;
}

// x, and the constants the engine may look for.
const VARIABLES = ["x", "k", "m", "b", "c", "p"];
const EMPTY: Input = { task: "pieces", count: 2, f1: "", f2: "", f3: "", a1: "", at1: "right", v1: "", a2: "", at2: "right", v2: "", f: "", lo: "", hi: "", k: "" };
const isBlank = (input: Input) => (input.task === "pieces" ? input.f1.trim() === "" || input.f2.trim() === "" : input.f.trim() === "");
const remember = () => [];
// A generated exercise carries what each question needs; the question stays the one chosen.
const fromExercise = (exercise: unknown, current: Input): Input => ({ ...EMPTY, ...(exercise as Partial<Input>), task: current.task });

export default function ContinuitePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="continuite"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("ct.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const piece = (name: "f1" | "f2" | "f3", label: string) => (
          <>
            <span className={styles.inputLabel}>{label}</span>
            <ExpressionField variables={VARIABLES} value={input[name]} label={label} onChange={(value) => set({ [name]: value })} />
          </>
        );
        const number = (name: "a1" | "a2" | "v1" | "v2" | "lo" | "hi" | "k", label: string) => (
          <Field label={label}>
            <TextField mono value={input[name]} invalid={invalidField === name} aria-label={label} onChange={(value) => set({ [name]: value })} />
          </Field>
        );
        const junction = (n: 1 | 2) => (
          <div className={styles.inputRow}>
            {number(`a${n}`, t(`ct.input.a${n}`))}
            <Field label={t(`ct.input.at${n}`)}>
              <Select
                label={t(`ct.input.at${n}`)}
                value={input[`at${n}`]}
                options={(["left", "right", "value"] as const).map((value) => ({ value, label: t(`ct.input.owner.${value}`) }))}
                onChange={(value) => set({ [`at${n}`]: value as Owner })}
              />
            </Field>
            {input[`at${n}`] === "value" && number(`v${n}`, t(`ct.input.v${n}`))}
          </div>
        );
        return (
          <div className={styles.inputGroup}>
            <div className={styles.inputRow}>
              <Segmented<Task>
                label={t("ct.input.task")}
                value={input.task}
                onChange={(task) => set({ task })}
                options={(["pieces", "expression", "tvi"] as const).map((value) => ({ value, label: t(`ct.task.${value}`) }))}
              />
            </div>
            {input.task === "pieces" ? (
              <>
                <div className={styles.inputRow}>
                  <Segmented<string>
                    size="s"
                    label={t("ct.input.count")}
                    value={String(input.count)}
                    onChange={(count) => set({ count: Number(count) })}
                    options={[
                      { value: "2", label: "2" },
                      { value: "3", label: "3" },
                    ]}
                  />
                </div>
                {piece("f1", t("ct.input.f1"))}
                {junction(1)}
                {piece("f2", t("ct.input.f2"))}
                {input.count === 3 && junction(2)}
                {input.count === 3 && piece("f3", t("ct.input.f3"))}
                <span className={styles.inputLabel}>{t("ct.input.hint.pieces")}</span>
              </>
            ) : (
              <>
                <ExpressionField variables={["x"]} value={input.f} prefix="f(x) =" label={t("ct.input.f")} onChange={(f) => set({ f })} />
                {input.task === "tvi" && (
                  <div className={styles.inputRow}>
                    {number("lo", t("ct.input.lo"))}
                    {number("hi", t("ct.input.hi"))}
                    {number("k", t("ct.input.k"))}
                  </div>
                )}
              </>
            )}
          </div>
        );
      }}
      practice={{ fromExercise }}
    />
  );
}

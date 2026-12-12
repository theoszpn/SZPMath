// Prix fictifs: a linear programme solved again with another right-hand side, or read through
// the ratios when it has a single constraint.
import { Minus, Plus } from "lucide-react";
import examples from "../../../../content/fr/examples/prix-fictifs.json";
import { Button } from "../../../components/Button";
import { Checkbox, Segmented } from "../../../components/Choice";
import { Field, NumberField, Select } from "../../../components/Field";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Sense = "max" | "min";
type Task = "resolve" | "ratios";
interface Input {
  task: Task;
  sense: Sense;
  objective: string;
  constraints: string[];
  nonneg: boolean;
  constraint: number;
  change: string;
}

const MAX_CONSTRAINTS = 5;
// The names the engine accepts: x, y (and z), or x1, x2 (and x3).
const VARIABLES = ["x", "y", "z", "x1", "x2", "x3"];
const EMPTY: Input = { task: "resolve", sense: "max", objective: "", constraints: ["", ""], nonneg: true, constraint: 1, change: "1" };
const isBlank = (input: Input) => input.objective.trim() === "" && input.constraints.every((constraint) => constraint.trim() === "");
const remember = () => [];

export default function PrixFictifsPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="prix-fictifs"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("pf.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("pf.input.task")}</span>
            <div className={styles.inputRow}>
              <Segmented<Task>
                label={t("pf.input.task")}
                value={input.task}
                onChange={(task) => set({ task })}
                options={[
                  { value: "resolve", label: t("pf.task.resolve") },
                  { value: "ratios", label: t("pf.task.ratios") },
                ]}
              />
            </div>
            <span className={styles.inputLabel}>{t("pl.input.sense")}</span>
            <div className={styles.inputRow}>
              <Segmented<Sense>
                label={t("pl.input.sense")}
                value={input.sense}
                onChange={(sense) => set({ sense })}
                options={[
                  { value: "max", label: t("pl.sense.max") },
                  { value: "min", label: t("pl.sense.min") },
                ]}
              />
            </div>
            <ExpressionField variables={VARIABLES} value={input.objective} placeholder={t("pl.input.objective.placeholder")} label={t("pl.input.objective")} onChange={(objective) => set({ objective })} />
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("pl.input.constraints")}</span>
            {input.constraints.map((constraint, index) => (
              <ExpressionField
                key={index}
                kind="relation"
                variables={VARIABLES}
                value={constraint}
                placeholder={t("pl.input.constraint.placeholder")}
                label={t("pl.input.constraint", { index: index + 1 })}
                onChange={(value) => set({ constraints: input.constraints.map((previous, i) => (i === index ? value : previous)) })}
              />
            ))}
            <div className={styles.inputRow}>
              <Button variant="ghost" size="s" icon={<Plus />} disabled={input.constraints.length >= MAX_CONSTRAINTS} onClick={() => set({ constraints: [...input.constraints, ""] })}>
                {t("pl.constraint.add")}
              </Button>
              <Button
                variant="ghost"
                size="s"
                icon={<Minus />}
                disabled={input.constraints.length <= 1}
                onClick={() => set({ constraints: input.constraints.slice(0, -1), constraint: Math.min(input.constraint, input.constraints.length - 1) })}
              >
                {t("pl.constraint.remove")}
              </Button>
            </div>
            <Checkbox checked={input.nonneg} onChange={(nonneg) => set({ nonneg })} label={t("pl.input.nonneg")} />
            <span className={styles.inputLabel}>{t(`pf.input.hint.${input.task}`)}</span>
          </div>
          <div className={styles.inputGroup}>
            {input.task === "resolve" && (
              <Field label={t("pf.input.constraint_number")}>
                <Select<string>
                  label={t("pf.input.constraint_number")}
                  value={String(input.constraint)}
                  onChange={(constraint) => set({ constraint: Number(constraint) })}
                  options={input.constraints.map((_, index) => ({ value: String(index + 1), label: t("pl.input.constraint", { index: index + 1 }) }))}
                />
              </Field>
            )}
            <Field label={t("pf.input.change")}>
              <NumberField aria-label={t("pf.input.change")} value={input.change} onChange={(change) => set({ change })} invalid={invalidField === "change"} />
            </Field>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

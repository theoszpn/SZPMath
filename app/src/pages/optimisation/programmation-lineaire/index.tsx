// Programmation linéaire: an objective and a few inequality constraints in two variables,
// solved by the vertex method.
import { Minus, Plus } from "lucide-react";
import examples from "../../../../content/fr/examples/programmation-lineaire.json";
import { Button } from "../../../components/Button";
import { Checkbox, Segmented } from "../../../components/Choice";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Sense = "max" | "min";
interface Input {
  sense: Sense;
  objective: string;
  constraints: string[];
  nonneg: boolean;
}

const MAX_CONSTRAINTS = 5;
// The names the engine accepts for the two variables: x and y, or x1 and x2.
const VARIABLES = ["x", "y", "z", "x1", "x2", "x3"];
const EMPTY: Input = { sense: "max", objective: "", constraints: ["", ""], nonneg: true };
const isBlank = (input: Input) => input.objective.trim() === "" && input.constraints.every((constraint) => constraint.trim() === "");
const remember = () => [];

export default function ProgrammationLineairePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="programmation-lineaire"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("pl.action")}
      remember={remember}
      form={({ input, set }) => (
        <>
          <div className={styles.inputGroup}>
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
              <Button variant="ghost" size="s" icon={<Minus />} disabled={input.constraints.length <= 1} onClick={() => set({ constraints: input.constraints.slice(0, -1) })}>
                {t("pl.constraint.remove")}
              </Button>
            </div>
            <Checkbox checked={input.nonneg} onChange={(nonneg) => set({ nonneg })} label={t("pl.input.nonneg")} />
            <span className={styles.inputLabel}>{t("pl.input.hint")}</span>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

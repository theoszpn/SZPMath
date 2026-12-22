// Dénombrement: n!, combinations, arrangements and the choice of the formula.
import examples from "../../../../content/fr/examples/denombrement.json";
import { RadioGroup, Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Task = "factorielle" | "combinaisons" | "arrangements" | "guide";
type Flag = "yes" | "no";
interface Input {
  task: Task;
  n: string;
  k: string;
  repetition: Flag;
  ordered: Flag;
  /** Set by a generated exercise: the worded situation the formula must be chosen for. */
  situation: string;
}

const TASKS: Task[] = ["factorielle", "combinaisons", "arrangements", "guide"];
const EMPTY: Input = { task: "combinaisons", n: "", k: "", repetition: "no", ordered: "yes", situation: "" };
const isBlank = (input: Input) => input.n.trim() === "";
const remember = () => [];
const flags: { value: Flag; label: string }[] = [
  { value: "yes", label: t("dn.yes") },
  { value: "no", label: t("dn.no") },
];

export default function DenombrementPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="denombrement"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("dn.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const generated = input.situation !== "";
        return (
        <>
          {generated && <p className={styles.inputHint}>{t("dn.input.generated")}</p>}
          {!generated && (
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("dn.input.task")}</span>
            <RadioGroup<Task> name="dn-task" label={t("dn.input.task")} value={input.task} onChange={(task) => set({ task, situation: "" })} options={TASKS.map((task) => ({ value: task, label: t(`dn.task.${task}`) }))} />
          </div>
          )}
          <div className={styles.inputRow}>
            <NumberField mono prefix={<InlineMath latex="n =" />} value={input.n} invalid={invalidField === "n"} aria-label={t("dn.input.n")} onChange={(n) => set({ n, situation: "" })} />
            {input.task !== "factorielle" && <NumberField mono prefix={<InlineMath latex="k =" />} value={input.k} invalid={invalidField === "k"} aria-label={t("dn.input.k")} onChange={(k) => set({ k, situation: "" })} />}
          </div>
          {!generated && (input.task === "arrangements" || input.task === "combinaisons" || input.task === "guide") && (
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("dn.input.repetition")}</span>
              <Segmented<Flag> label={t("dn.input.repetition")} value={input.repetition} onChange={(repetition) => set({ repetition, situation: "" })} options={flags} />
            </div>
          )}
          {!generated && input.task === "guide" && (
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("dn.input.ordered")}</span>
              <Segmented<Flag> label={t("dn.input.ordered")} value={input.ordered} onChange={(ordered) => set({ ordered, situation: "" })} options={flags} />
            </div>
          )}
        </>
        );
      }}
      practice={{}}
    />
  );
}

// Analyse de la variance à un facteur: k groups, typed as series or as a summary per group.
import examples from "../../../../content/fr/examples/anova.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Mode = "series" | "summary";
interface Input {
  mode: Mode;
  alpha: string;
  table?: string[][];
  summary?: string[][];
}

const MODES: Mode[] = ["series", "summary"];
const GROUPS = Array.from({ length: 6 }, (_, i) => ({ key: `g${i + 1}`, head: `G_{${i + 1}}` }));
const SUMMARY = [
  { key: "n", head: "n_j" },
  { key: "m", head: "\\bar x_j" },
  { key: "v", head: "V_j" },
];
const grid = (rows: number, width: number, source?: string[][]) => Array.from({ length: Math.max(rows, source?.length ?? 0) }, (_, r) => Array.from({ length: width }, (_, c) => source?.[r]?.[c] ?? ""));
const tableOf = (input: Input) => grid(6, GROUPS.length, input.table);
const summaryOf = (input: Input) => grid(3, SUMMARY.length, input.summary);
const isBlank = (input: Input) => [...tableOf(input), ...summaryOf(input)].every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => (input.mode === "series" ? [{ type: "table" as const, value: tableOf(input) }] : []);

export default function AnovaPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="anova"
      initial={{ mode: "series", alpha: "0,05" }}
      isBlank={isBlank}
      examples={examples as unknown as { id: string; name: string; input: Input }[]}
      actionLabel={t("an.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("an.input.mode")}</span>
            <Segmented<Mode> label={t("an.input.mode")} value={input.mode} onChange={(mode) => set({ mode })} options={MODES.map((mode) => ({ value: mode, label: t(`an.mode.${mode}`) }))} />
          </div>
          {input.mode === "series" ? (
            <DataTableField field="table" label={t("an.input.data")} hint={t("an.input.hint")} columns={GROUPS} rows={tableOf(input)} onChange={(table) => set({ table })} minRows={2} maxRows={40} invalidField={invalidField} />
          ) : (
            <DataTableField field="summary" label={t("an.input.summary")} hint={t("an.input.summary.hint")} columns={SUMMARY} rows={summaryOf(input)} onChange={(summary) => set({ summary })} minRows={2} maxRows={6} invalidField={invalidField} />
          )}
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("an.input.alpha")}</span>
            <div className={styles.inputRow}>
              <NumberField mono value={input.alpha} invalid={invalidField === "alpha"} aria-label={t("an.input.alpha")} placeholder={t("an.placeholder.alpha")} onChange={(alpha) => set({ alpha })} />
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

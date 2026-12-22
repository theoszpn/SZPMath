// Khi-deux d'indépendance: a contingency table with its row and column names; the switch changes only the wording.
import examples from "../../../../content/fr/examples/khi2-independance.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Kind = "independence" | "homogeneity";
interface Input {
  kind: Kind;
  alpha: string;
  table?: string[][];
}

const KINDS: Kind[] = ["independence", "homogeneity"];
const COLUMNS = ["a", "b", "c", "d", "e", "f", "g"].map((key, i) => ({ key, head: i === 0 ? "\\;" : `y_{${i}}` }));
const blank = () => Array.from({ length: 4 }, () => Array.from({ length: COLUMNS.length }, () => ""));
// An example (or pasted data) may be narrower than the table: pad it so every column stays editable.
const rowsOf = (input: Input) => (input.table ?? blank()).map((row) => Array.from({ length: COLUMNS.length }, (_, c) => row[c] ?? ""));
const isBlank = (input: Input) => rowsOf(input).every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: rowsOf(input) }];

export default function Khi2IndependancePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="khi2-independance"
      initial={{ kind: "independence", alpha: "0,05" }}
      isBlank={isBlank}
      examples={examples as unknown as { id: string; name: string; input: Input }[]}
      actionLabel={t("ki.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("ki.input.kind")}</span>
            <Segmented<Kind> label={t("ki.input.kind")} value={input.kind} onChange={(kind) => set({ kind })} options={KINDS.map((kind) => ({ value: kind, label: t(`ki.kind.${kind}`) }))} />
          </div>
          <DataTableField field="table" label={t("ki.input.data")} hint={t("ki.input.hint")} columns={COLUMNS} rows={rowsOf(input)} onChange={(table) => set({ table })} minRows={3} maxRows={9} free invalidField={invalidField} />
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("ki.input.alpha")}</span>
            <div className={styles.inputRow}>
              <NumberField mono value={input.alpha} invalid={invalidField === "alpha"} aria-label={t("ki.input.alpha")} placeholder={t("ki.placeholder.alpha")} onChange={(alpha) => set({ alpha })} />
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

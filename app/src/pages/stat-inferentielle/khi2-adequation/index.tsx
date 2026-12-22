// Khi-deux d'adéquation: observed counts against a uniform law, given proportions, a binomial or a Poisson law.
import examples from "../../../../content/fr/examples/khi2-adequation.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Law = "uniform" | "proportions" | "binomial" | "poisson";
interface Input {
  law: Law;
  alpha: string;
  n: string;
  p: string;
  lambda: string;
  uniform?: string[][];
  proportions?: string[][];
  binomial?: string[][];
  poisson?: string[][];
}

const LAWS: Law[] = ["uniform", "proportions", "binomial", "poisson"];
const TABLES: Record<Law, { columns: { key: string; head: string }[]; free: boolean }> = {
  uniform: { columns: [{ key: "x", head: "x_i" }, { key: "n", head: "n_i" }], free: true },
  proportions: { columns: [{ key: "x", head: "x_i" }, { key: "n", head: "n_i" }, { key: "p", head: "p_i" }], free: true },
  binomial: { columns: [{ key: "x", head: "x_i" }, { key: "n", head: "n_i" }], free: false },
  poisson: { columns: [{ key: "x", head: "x_i" }, { key: "n", head: "n_i" }], free: false },
};
const blank = (rows: number, width: number) => Array.from({ length: rows }, () => Array.from({ length: width }, () => ""));
const EMPTY: Input = { law: "uniform", alpha: "0,05", n: "", p: "", lambda: "" };
const rowsOf = (input: Input) => input[input.law] ?? blank(4, TABLES[input.law].columns.length);
const isBlank = (input: Input) => rowsOf(input).every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: rowsOf(input) }];

export default function Khi2AdequationPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="khi2-adequation"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as unknown as { id: string; name: string; input: Input }[]}
      actionLabel={t("ka.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const table = TABLES[input.law];
        return (
          <>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("ka.input.law")}</span>
              <Segmented<Law> label={t("ka.input.law")} value={input.law} onChange={(law) => set({ law })} options={LAWS.map((law) => ({ value: law, label: t(`ka.law.${law}`) }))} />
            </div>
            <DataTableField
              key={input.law}
              field={input.law}
              label={t("ka.input.data")}
              hint={t(`ka.input.hint.${input.law}`)}
              columns={table.columns}
              rows={rowsOf(input)}
              onChange={(rows) => set({ [input.law]: rows })}
              minRows={2}
              maxRows={20}
              free={table.free}
              invalidField={invalidField}
            />
            {input.law === "binomial" && (
              <div className={styles.inputRow}>
                <NumberField mono value={input.n} invalid={invalidField === "n"} aria-label={t("ka.input.n")} placeholder={t("ka.placeholder.n")} onChange={(n) => set({ n })} />
                <NumberField mono value={input.p} invalid={invalidField === "p"} aria-label={t("ka.input.p")} placeholder={t("ka.placeholder.p")} onChange={(p) => set({ p })} />
              </div>
            )}
            {input.law === "poisson" && (
              <div className={styles.inputRow}>
                <NumberField mono value={input.lambda} invalid={invalidField === "lambda"} aria-label={t("ka.input.lambda")} placeholder={t("ka.placeholder.lambda")} onChange={(lambda) => set({ lambda })} />
              </div>
            )}
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("ka.input.alpha")}</span>
              <div className={styles.inputRow}>
                <NumberField mono value={input.alpha} invalid={invalidField === "alpha"} aria-label={t("ka.input.alpha")} placeholder={t("ka.placeholder.alpha")} onChange={(alpha) => set({ alpha })} />
              </div>
            </div>
          </>
        );
      }}
      practice={{}}
    />
  );
}

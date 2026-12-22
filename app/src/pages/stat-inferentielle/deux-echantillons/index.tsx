// Comparaison de deux échantillons: two means (independent or paired), two proportions, two variances.
import examples from "../../../../content/fr/examples/deux-echantillons.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Design = "independent" | "paired" | "proportions" | "variances";
type Source = "summary" | "series";
type Side = "two" | "lt" | "gt";
interface Input {
  design: Design;
  source: Source;
  alpha: string;
  side: Side;
  n1: string;
  m1: string;
  s1: string;
  n2: string;
  m2: string;
  s2: string;
  k1: string;
  k2: string;
  table?: string[][];
}

const DESIGNS: Design[] = ["independent", "paired", "proportions", "variances"];
const SOURCES: Source[] = ["summary", "series"];
const SIDES: Side[] = ["two", "lt", "gt"];
const EMPTY: Input = { design: "independent", source: "summary", alpha: "0,05", side: "two", n1: "", m1: "", s1: "", n2: "", m2: "", s2: "", k1: "", k2: "" };
const COLUMNS = [
  { key: "x", head: "x_i" },
  { key: "y", head: "y_i" },
];
const blank = () => Array.from({ length: 6 }, () => ["", ""]);
const rowsOf = (input: Input) => (input.table && input.table.length > 0 ? input.table : blank()).map((row) => [row[0] ?? "", row[1] ?? ""]);
const isBlank = (input: Input) => [input.n1, input.m1, input.s1, input.n2, input.m2, input.s2, input.k1, input.k2].every((v) => v.trim() === "") && rowsOf(input).every((row) => row.every((c) => c.trim() === ""));
const remember = (input: Input) => (input.source === "series" ? [{ type: "table" as const, value: rowsOf(input) }] : []);

export default function DeuxEchantillonsPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="deux-echantillons"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as unknown as { id: string; name: string; input: Input }[]}
      actionLabel={t("de.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const field = (key: keyof Input, label: string, placeholder: string) => (
          <NumberField key={key} mono value={String(input[key] ?? "")} invalid={invalidField === key} aria-label={label} placeholder={placeholder} onChange={(value) => set({ [key]: value } as Partial<Input>)} />
        );
        const series = input.source === "series" && input.design !== "proportions";
        return (
          <>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("de.input.design")}</span>
              <Segmented<Design> label={t("de.input.design")} value={input.design} onChange={(design) => set({ design, ...(design === "proportions" ? { source: "summary" as Source } : {}) })} options={DESIGNS.map((design) => ({ value: design, label: t(`de.design.${design}`) }))} />
            </div>
            {input.design !== "proportions" && (
              <div className={styles.inputGroup}>
                <span className={styles.inputLabel}>{t("de.input.source")}</span>
                <Segmented<Source> label={t("de.input.source")} value={input.source} onChange={(source) => set({ source })} options={SOURCES.map((source) => ({ value: source, label: t(`de.source.${source}`) }))} />
              </div>
            )}
            {series ? (
              <DataTableField field="table" label={t(input.design === "paired" ? "de.input.data.paired" : "de.input.data")} hint={t("de.input.hint")} columns={COLUMNS} rows={rowsOf(input)} onChange={(table) => set({ table })} minRows={2} maxRows={60} invalidField={invalidField} />
            ) : (
              <div className={styles.inputRow}>
                {input.design === "independent" && [field("n1", t("de.input.n1"), t("de.placeholder.n")), field("m1", t("de.input.m1"), t("de.placeholder.m")), field("s1", t("de.input.s1"), t("de.placeholder.s")),
                  field("n2", t("de.input.n2"), t("de.placeholder.n")), field("m2", t("de.input.m2"), t("de.placeholder.m")), field("s2", t("de.input.s2"), t("de.placeholder.s"))]}
                {input.design === "paired" && [field("n1", t("de.input.n.paired"), t("de.placeholder.n")), field("m1", t("de.input.md"), t("de.placeholder.m")), field("s1", t("de.input.sd"), t("de.placeholder.s"))]}
                {input.design === "proportions" && [field("n1", t("de.input.n1"), t("de.placeholder.n")), field("k1", t("de.input.k1"), t("de.placeholder.k")),
                  field("n2", t("de.input.n2"), t("de.placeholder.n")), field("k2", t("de.input.k2"), t("de.placeholder.k"))]}
                {input.design === "variances" && [field("n1", t("de.input.n1"), t("de.placeholder.n")), field("s1", t("de.input.s1"), t("de.placeholder.s")),
                  field("n2", t("de.input.n2"), t("de.placeholder.n")), field("s2", t("de.input.s2"), t("de.placeholder.s"))]}
              </div>
            )}
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("de.input.side")}</span>
              <div className={styles.inputRow}>
                <Segmented<Side> label={t("de.input.side")} value={input.side} onChange={(side) => set({ side })} options={SIDES.map((side) => ({ value: side, label: t(`de.side.${side}`) }))} />
                <NumberField mono value={input.alpha} invalid={invalidField === "alpha"} aria-label={t("de.input.alpha")} placeholder={t("de.placeholder.alpha")} onChange={(alpha) => set({ alpha })} />
              </div>
            </div>
          </>
        );
      }}
      practice={{}}
    />
  );
}

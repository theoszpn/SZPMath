// Comparaison de deux échantillons: two means (independent or paired), two proportions, two variances.
import examples from "../../../../content/fr/examples/deux-echantillons.json";
import { Segmented } from "../../../components/Choice";
import type { ReactNode } from "react";
import { Field, NumberField, Select } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import form from "../Form.module.css";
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
        const field = (key: keyof Input, label: string, aria: string, placeholder: string) => (
          <Field key={key} label={label}>
            <NumberField mono className={form.full} value={String(input[key] ?? "")} invalid={invalidField === key} aria-label={aria} placeholder={placeholder} onChange={(value) => set({ [key]: value } as Partial<Input>)} />
          </Field>
        );
        const group = (title: string, ...fields: ReactNode[]) => (
          <div className={styles.inputGroup} key={title}>
            <span className={styles.inputLabel}>{title}</span>
            <div className={form.fields}>{fields}</div>
          </div>
        );
        const n = (k: "n1" | "n2", aria: string) => field(k, t("de.label.n"), aria, t("de.placeholder.n"));
        const m = (k: "m1" | "m2", aria: string, label = t("de.label.m")) => field(k, label, aria, t("de.placeholder.m"));
        const sd = (k: "s1" | "s2", aria: string) => field(k, t("de.label.s"), aria, t("de.placeholder.s"));
        const kk = (k: "k1" | "k2", aria: string) => field(k, t("de.label.k"), aria, t("de.placeholder.k"));
        const series = input.source === "series" && input.design !== "proportions";
        return (
          <>
            <Field label={t("de.input.design")}>
              <Select<Design>
                label={t("de.input.design")}
                value={input.design}
                onChange={(design) => set({ design, ...(design === "proportions" ? { source: "summary" as Source } : {}) })}
                options={DESIGNS.map((design) => ({ value: design, label: t(`de.design.${design}`) }))}
              />
            </Field>
            {input.design !== "proportions" && (
              <div className={styles.inputGroup}>
                <span className={styles.inputLabel}>{t("de.input.source")}</span>
                <Segmented<Source> label={t("de.input.source")} value={input.source} onChange={(source) => set({ source })} options={SOURCES.map((source) => ({ value: source, label: t(`de.source.${source}`) }))} />
              </div>
            )}
            {series ? (
              <DataTableField field="table" label={t(input.design === "paired" ? "de.input.data.paired" : "de.input.data")} hint={t(input.design === "paired" ? "de.input.hint.paired" : "de.input.hint")} columns={COLUMNS} rows={rowsOf(input)} onChange={(table) => set({ table })} minRows={2} maxRows={60} invalidField={invalidField} />
            ) : (
              <>
                {input.design === "independent" && [
                  group(t("de.group.1"), n("n1", t("de.input.n1")), m("m1", t("de.input.m1")), sd("s1", t("de.input.s1"))),
                  group(t("de.group.2"), n("n2", t("de.input.n2")), m("m2", t("de.input.m2")), sd("s2", t("de.input.s2"))),
                ]}
                {input.design === "paired" && group(t("de.group.paired"), n("n1", t("de.input.n.paired")), m("m1", t("de.input.md")), sd("s1", t("de.input.sd")))}
                {input.design === "proportions" && [
                  group(t("de.group.1"), n("n1", t("de.input.n1")), kk("k1", t("de.input.k1"))),
                  group(t("de.group.2"), n("n2", t("de.input.n2")), kk("k2", t("de.input.k2"))),
                ]}
                {input.design === "variances" && [
                  group(t("de.group.1"), n("n1", t("de.input.n1")), sd("s1", t("de.input.s1"))),
                  group(t("de.group.2"), n("n2", t("de.input.n2")), sd("s2", t("de.input.s2"))),
                ]}
              </>
            )}
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("de.input.side")}</span>
              <Segmented<Side> label={t("de.input.side")} value={input.side} onChange={(side) => set({ side })} options={SIDES.map((side) => ({ value: side, label: t(`de.side.${side}`) }))} />
              <div className={form.fields}>
                <Field label={t("de.label.alpha")}>
                  <NumberField mono className={form.full} value={input.alpha} invalid={invalidField === "alpha"} aria-label={t("de.input.alpha")} placeholder={t("de.placeholder.alpha")} onChange={(alpha) => set({ alpha })} />
                </Field>
              </div>
            </div>
          </>
        );
      }}
      practice={{}}
    />
  );
}

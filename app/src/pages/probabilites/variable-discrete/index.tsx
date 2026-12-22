// Variable aléatoire discrète: a law given as a table, its espérance, variance and an event.
import examples from "../../../../content/fr/examples/variable-discrete.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Op = "eq" | "le" | "lt" | "ge" | "gt" | "between";
interface Input {
  /** One row per value: x then its probability (one probability may be left empty). */
  data: string[][];
  event: { op: Op; a: string; b: string };
}

const OPS: Op[] = ["eq", "le", "lt", "ge", "gt", "between"];
const EMPTY: Input = { data: Array.from({ length: 5 }, () => ["", ""]), event: { op: "le", a: "", b: "" } };
const isBlank = (input: Input) => input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: input.data }];

export default function VariableDiscretePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="variable-discrete"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("vd.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <DataTableField
            field="data"
            label={t("vd.input.data")}
            hint={t("vd.input.hint")}
            columns={[
              { key: "x", head: "x_i" },
              { key: "p", head: "P(X = x_i)" },
            ]}
            rows={input.data}
            onChange={(data) => set({ data })}
            minRows={2}
            maxRows={20}
            invalidField={invalidField}
          />
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("vd.input.event")}</span>
            <div className={styles.inputRow}>
              <Segmented<Op>
                label={t("vd.input.event.op")}
                value={input.event.op}
                onChange={(op) => set({ event: { ...input.event, op } })}
                options={OPS.map((op) => ({ value: op, label: t(`vd.op.${op}`) }))}
              />
              <NumberField mono prefix={<InlineMath latex={input.event.op === "between" ? "x_1 =" : "x ="} />} value={input.event.a} invalid={invalidField === "event.a"} aria-label={t("vd.input.event.a")} onChange={(a) => set({ event: { ...input.event, a } })} />
              {input.event.op === "between" && (
                <NumberField mono prefix={<InlineMath latex="x_2 =" />} value={input.event.b} invalid={invalidField === "event.b"} aria-label={t("vd.input.event.b")} onChange={(b) => set({ event: { ...input.event, b } })} />
              )}
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

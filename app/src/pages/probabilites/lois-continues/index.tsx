// Lois continues: uniforme, exponentielle and normale; a probability or the inverse reading.
import examples from "../../../../content/fr/examples/lois-continues.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Law = "uniforme" | "exponentielle" | "normale";
type Mode = "event" | "inverse";
type Op = "le" | "ge" | "between";
interface Input {
  law: Law;
  a: string;
  b: string;
  lam: string;
  m: string;
  var: string;
  mode: Mode;
  event: { op: Op; a: string; b: string };
  p: string;
  situation: string;
}

const LAWS: Law[] = ["uniforme", "exponentielle", "normale"];
const MODES: Mode[] = ["event", "inverse"];
const OPS: Op[] = ["le", "ge", "between"];
const EMPTY: Input = { law: "normale", a: "", b: "", lam: "", m: "", var: "", mode: "event", event: { op: "le", a: "", b: "" }, p: "", situation: "" };
const isBlank = (input: Input) => [input.a, input.b, input.lam, input.m, input.var].every((value) => value.trim() === "");
const remember = () => [];

export default function LoisContinuesPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="lois-continues"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("lc.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("lc.input.law")}</span>
            <Segmented<Law> label={t("lc.input.law")} value={input.law} onChange={(law) => set({ law })} options={LAWS.map((law) => ({ value: law, label: t(`lc.law.${law}`) }))} />
          </div>
          <div className={styles.inputRow}>
            {input.law === "uniforme" && (
              <>
                <NumberField mono prefix={<InlineMath latex="a =" />} value={input.a} invalid={invalidField === "a"} aria-label={t("lc.input.a")} onChange={(a) => set({ a })} />
                <NumberField mono prefix={<InlineMath latex="b =" />} value={input.b} invalid={invalidField === "b"} aria-label={t("lc.input.b")} onChange={(b) => set({ b })} />
              </>
            )}
            {input.law === "exponentielle" && <NumberField mono prefix={<InlineMath latex="\lambda =" />} value={input.lam} invalid={invalidField === "lam"} aria-label={t("lc.input.lam")} onChange={(lam) => set({ lam })} />}
            {input.law === "normale" && (
              <>
                <NumberField mono prefix={<InlineMath latex="m =" />} value={input.m} invalid={invalidField === "m"} aria-label={t("lc.input.m")} onChange={(m) => set({ m })} />
                <NumberField mono prefix={<InlineMath latex="\sigma^2 =" />} value={input.var} invalid={invalidField === "var"} aria-label={t("lc.input.var")} onChange={(v) => set({ var: v })} />
              </>
            )}
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("lc.input.mode")}</span>
            <Segmented<Mode> label={t("lc.input.mode")} value={input.mode} onChange={(mode) => set({ mode, event: { ...input.event, op: mode === "inverse" && input.event.op === "between" ? "le" : input.event.op } })} options={MODES.map((mode) => ({ value: mode, label: t(`lc.mode.${mode}`) }))} />
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{input.mode === "event" ? t("lc.input.event") : t("lc.input.inverse")}</span>
            <div className={styles.inputRow}>
              <Segmented<Op>
                label={t("lc.input.event.op")}
                value={input.event.op}
                onChange={(op) => set({ event: { ...input.event, op } })}
                options={(input.mode === "event" ? OPS : OPS.filter((op) => op !== "between")).map((op) => ({ value: op, label: t(`lc.op.${op}`) }))}
              />
              {input.mode === "event" ? (
                <>
                  <NumberField mono prefix={<InlineMath latex={input.event.op === "between" ? "x_1 =" : "x ="} />} value={input.event.a} invalid={invalidField === "event.a"} aria-label={t("lc.input.event.a")} onChange={(a) => set({ event: { ...input.event, a } })} />
                  {input.event.op === "between" && (
                    <NumberField mono prefix={<InlineMath latex="x_2 =" />} value={input.event.b} invalid={invalidField === "event.b"} aria-label={t("lc.input.event.b")} onChange={(b) => set({ event: { ...input.event, b } })} />
                  )}
                </>
              ) : (
                <NumberField mono prefix={<InlineMath latex="p =" />} value={input.p} invalid={invalidField === "p"} aria-label={t("lc.input.p")} onChange={(p) => set({ p })} />
              )}
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

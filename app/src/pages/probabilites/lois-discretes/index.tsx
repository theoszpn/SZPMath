// Lois discrètes: Bernoulli, binomiale, Poisson and géométrique, with an event, the moments and practice.
import examples from "../../../../content/fr/examples/lois-discretes.json";
import { RadioGroup, Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Law = "bernoulli" | "binomiale" | "poisson" | "geometrique";
type Op = "eq" | "le" | "lt" | "ge" | "gt" | "between";
interface Input {
  law: Law;
  n: string;
  p: string;
  lam: string;
  event: { op: Op; a: string; b: string };
  /** Set by a generated exercise: the worded situation whose law must be recognised. */
  situation: string;
}

const LAWS: Law[] = ["bernoulli", "binomiale", "poisson", "geometrique"];
const OPS: Op[] = ["eq", "le", "lt", "ge", "gt", "between"];
const EMPTY: Input = { law: "binomiale", n: "", p: "", lam: "", event: { op: "le", a: "", b: "" }, situation: "" };
const isBlank = (input: Input) => input.p.trim() === "" && input.lam.trim() === "" && input.n.trim() === "";
const remember = () => [];

export default function LoisDiscretesPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="lois-discretes"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("ld.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          {input.situation !== "" && <p className={styles.inputHint}>{t("ld.input.generated")}</p>}
          {input.situation === "" && (
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("ld.input.law")}</span>
            <RadioGroup<Law> name="ld-law" label={t("ld.input.law")} value={input.law} onChange={(law) => set({ law, situation: "" })} options={LAWS.map((law) => ({ value: law, label: t(`ld.law.${law}`) }))} />
          </div>
          )}
          {input.situation === "" && (
          <div className={styles.inputRow}>
            {input.law === "binomiale" && <NumberField mono prefix={<InlineMath latex="n =" />} value={input.n} invalid={invalidField === "n"} aria-label={t("ld.input.n")} onChange={(n) => set({ n, situation: "" })} />}
            {input.law !== "poisson" && <NumberField mono prefix={<InlineMath latex="p =" />} value={input.p} invalid={invalidField === "p"} aria-label={t("ld.input.p")} onChange={(p) => set({ p, situation: "" })} />}
            {input.law === "poisson" && <NumberField mono prefix={<InlineMath latex="\lambda =" />} value={input.lam} invalid={invalidField === "lam"} aria-label={t("ld.input.lam")} onChange={(lam) => set({ lam, situation: "" })} />}
          </div>
          )}
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("ld.input.event")}</span>
            <div className={styles.inputRow}>
              <Segmented<Op>
                label={t("ld.input.event.op")}
                value={input.event.op}
                onChange={(op) => set({ event: { ...input.event, op }, situation: "" })}
                options={OPS.map((op) => ({ value: op, label: t(`ld.op.${op}`) }))}
              />
              <NumberField mono prefix={<InlineMath latex={input.event.op === "between" ? "k_1 =" : "k ="} />} value={input.event.a} invalid={invalidField === "event.a"} aria-label={t("ld.input.event.a")} onChange={(a) => set({ event: { ...input.event, a }, situation: "" })} />
              {input.event.op === "between" && (
                <NumberField mono prefix={<InlineMath latex="k_2 =" />} value={input.event.b} invalid={invalidField === "event.b"} aria-label={t("ld.input.event.b")} onChange={(b) => set({ event: { ...input.event, b }, situation: "" })} />
              )}
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

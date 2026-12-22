// Khi-deux, Student, Fisher: the definition, a probability by the distribution function, a quantile.
import examples from "../../../../content/fr/examples/khi2-student-fisher.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Law = "khi2" | "student" | "fisher";
type Query = "cdf" | "tail" | "quantile";
interface Input {
  law: Law;
  k: string;
  d1: string;
  d2: string;
  query: Query;
  x: string;
  alpha: string;
  n: string;
}

const LAWS: Law[] = ["khi2", "student", "fisher"];
const QUERIES: Query[] = ["cdf", "tail", "quantile"];
const EMPTY: Input = { law: "khi2", k: "", d1: "", d2: "", query: "cdf", x: "", alpha: "", n: "" };
const isBlank = (input: Input) => [input.k, input.d1, input.d2, input.x, input.alpha].every((value) => value.trim() === "");
const remember = () => [];

export default function Khi2StudentFisherPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="khi2-student-fisher"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("ksf.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("ksf.input.law")}</span>
            <Segmented<Law> label={t("ksf.input.law")} value={input.law} onChange={(law) => set({ law, n: "" })} options={LAWS.map((law) => ({ value: law, label: t(`ksf.law.${law}`) }))} />
          </div>
          <div className={styles.inputRow}>
            {input.law === "fisher" ? (
              <>
                <NumberField mono prefix={<InlineMath latex="d_1 =" />} value={input.d1} invalid={invalidField === "d1"} aria-label={t("ksf.input.d1")} placeholder={t("ksf.placeholder.k")} onChange={(d1) => set({ d1, n: "" })} />
                <NumberField mono prefix={<InlineMath latex="d_2 =" />} value={input.d2} invalid={invalidField === "d2"} aria-label={t("ksf.input.d2")} placeholder={t("ksf.placeholder.k")} onChange={(d2) => set({ d2, n: "" })} />
              </>
            ) : (
              <NumberField mono prefix={<InlineMath latex="k =" />} value={input.k} invalid={invalidField === "k"} aria-label={t("ksf.input.k")} placeholder={t("ksf.placeholder.k")} onChange={(k) => set({ k, n: "" })} />
            )}
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("ksf.input.query")}</span>
            <div className={styles.inputRow}>
              <Segmented<Query> label={t("ksf.input.query")} value={input.query} onChange={(query) => set({ query })} options={QUERIES.map((query) => ({ value: query, label: t(`ksf.query.${query}`) }))} />
              {input.query === "quantile" ? (
                <NumberField mono prefix={<InlineMath latex="\alpha =" />} value={input.alpha} invalid={invalidField === "alpha"} aria-label={t("ksf.input.alpha")} placeholder={t("ksf.placeholder.alpha")} onChange={(alpha) => set({ alpha })} />
              ) : (
                <NumberField mono prefix={<InlineMath latex="x =" />} value={input.x} invalid={invalidField === "x"} aria-label={t("ksf.input.x")} onChange={(x) => set({ x })} />
              )}
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

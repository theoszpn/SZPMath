// Moyenne d'échantillon: the law of the sample mean through the TLC, a probability on it, the loi des grands nombres.
import examples from "../../../../content/fr/examples/moyenne-echantillon.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Kind = "sigma" | "var";
type Op = "le" | "ge" | "between";
interface Input {
  m: string;
  kind: Kind;
  s: string;
  n: string;
  event: { op: Op; a: string; b: string };
}

const KINDS: Kind[] = ["sigma", "var"];
const OPS: Op[] = ["le", "ge", "between"];
const EMPTY: Input = { m: "", kind: "sigma", s: "", n: "", event: { op: "le", a: "", b: "" } };
const isBlank = (input: Input) => [input.m, input.s, input.n].every((value) => value.trim() === "");
const remember = () => [];

export default function MoyenneEchantillonPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="moyenne-echantillon"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("me.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("me.input.population")}</span>
            <div className={styles.inputRow}>
              <NumberField mono prefix={<InlineMath latex="m =" />} value={input.m} invalid={invalidField === "m"} aria-label={t("me.input.m")} placeholder={t("me.placeholder.m")} onChange={(m) => set({ m })} />
              <NumberField mono prefix={<InlineMath latex="n =" />} value={input.n} invalid={invalidField === "n"} aria-label={t("me.input.n")} placeholder={t("me.placeholder.n")} onChange={(n) => set({ n })} />
            </div>
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("me.input.kind")}</span>
            <div className={styles.inputRow}>
              <Segmented<Kind> label={t("me.input.kind")} value={input.kind} onChange={(kind) => set({ kind })} options={KINDS.map((kind) => ({ value: kind, label: t(`me.kind.${kind}`) }))} />
              <NumberField mono prefix={<InlineMath latex={input.kind === "sigma" ? "\\sigma =" : "\\sigma^2 ="} />} value={input.s} invalid={invalidField === "s"} aria-label={t(`me.input.s.${input.kind}`)} placeholder={t("me.placeholder.s")} onChange={(s) => set({ s })} />
            </div>
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("me.input.event")}</span>
            <div className={styles.inputRow}>
              <Segmented<Op> label={t("me.input.event.op")} value={input.event.op} onChange={(op) => set({ event: { ...input.event, op } })} options={OPS.map((op) => ({ value: op, label: t(`me.op.${op}`) }))} />
              <NumberField mono prefix={<InlineMath latex={input.event.op === "between" ? "\\bar{x}_1 =" : "\\bar{x} ="} />} value={input.event.a} invalid={invalidField === "event.a"} aria-label={t("me.input.event.a")} onChange={(a) => set({ event: { ...input.event, a } })} />
              {input.event.op === "between" && (
                <NumberField mono prefix={<InlineMath latex="\bar{x}_2 =" />} value={input.event.b} invalid={invalidField === "event.b"} aria-label={t("me.input.event.b")} onChange={(b) => set({ event: { ...input.event, b } })} />
              )}
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

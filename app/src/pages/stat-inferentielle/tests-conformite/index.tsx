// Tests de conformité: a mean, a proportion or a Poisson intensity against a reference value, two- or one-sided.
import examples from "../../../../content/fr/examples/tests-conformite.json";
import { Segmented } from "../../../components/Choice";
import { Field, NumberField } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import form from "../Form.module.css";
import { SolverPage } from "../../SolverPage";

type Param = "mean" | "proportion" | "poisson";
type Kind = "sample" | "known";
type Side = "two" | "lt" | "gt";
interface Input {
  param: Param;
  n: string;
  xbar: string;
  s: string;
  ref: string;
  kind: Kind;
  alpha: string;
  side: Side;
}

const PARAMS: Param[] = ["mean", "proportion", "poisson"];
const KINDS: Kind[] = ["sample", "known"];
const SIDES: Side[] = ["two", "lt", "gt"];
const EMPTY: Input = { param: "mean", n: "", xbar: "", s: "", ref: "", kind: "sample", alpha: "0,05", side: "two" };
const isBlank = (input: Input) => [input.n, input.xbar, input.s, input.ref].every((value) => value.trim() === "");
const remember = () => [];

export default function TestsConformitePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="tests-conformite"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("tc.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const number = (name: "n" | "xbar" | "ref" | "s" | "alpha", label: string, aria: string, placeholder: string) => (
          <Field label={label}>
            <NumberField mono className={form.full} value={input[name]} invalid={invalidField === name} aria-label={aria} placeholder={placeholder} onChange={(value) => set({ [name]: value })} />
          </Field>
        );
        return (
          <>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("tc.input.param")}</span>
              <Segmented<Param> label={t("tc.input.param")} value={input.param} onChange={(param) => set({ param })} options={PARAMS.map((param) => ({ value: param, label: t(`tc.param.${param}`) }))} />
            </div>
            <div className={form.fields}>
              {number("n", t("tc.label.n"), t("tc.input.n"), t("tc.placeholder.n"))}
              {number("xbar", t(`tc.label.xbar.${input.param}`), t(`tc.input.xbar.${input.param}`), t(`tc.placeholder.xbar.${input.param}`))}
              {number("ref", t(`tc.label.ref.${input.param}`), t(`tc.input.ref.${input.param}`), t(`tc.placeholder.ref.${input.param}`))}
            </div>
            {input.param === "mean" && (
              <div className={styles.inputGroup}>
                <span className={styles.inputLabel}>{t("tc.input.kind")}</span>
                <Segmented<Kind> label={t("tc.input.kind")} value={input.kind} onChange={(kind) => set({ kind })} options={KINDS.map((kind) => ({ value: kind, label: t(`tc.kind.${kind}`) }))} />
                <div className={form.fields}>{number("s", t(`tc.label.s.${input.kind}`), t("tc.input.s"), t("tc.placeholder.s"))}</div>
              </div>
            )}
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("tc.input.side")}</span>
              <Segmented<Side> label={t("tc.input.side")} value={input.side} onChange={(side) => set({ side })} options={SIDES.map((side) => ({ value: side, label: t(`tc.side.${side}`) }))} />
              <div className={form.fields}>{number("alpha", t("tc.label.alpha"), t("tc.input.alpha"), t("tc.placeholder.alpha"))}</div>
            </div>
          </>
        );
      }}
      practice={{}}
    />
  );
}

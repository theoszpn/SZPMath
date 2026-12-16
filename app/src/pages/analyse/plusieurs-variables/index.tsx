// Functions of two or three variables: domain, partial derivatives, gradient, level curve, tangent plane.
import examples from "../../../../content/fr/examples/plusieurs-variables.json";
import { Segmented } from "../../../components/Choice";
import { Field, TextField } from "../../../components/Field";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

interface Input {
  count: number;
  f: string;
  a: string;
  b: string;
  c: string;
}

const EMPTY: Input = { count: 2, f: "", a: "", b: "", c: "" };
const isBlank = (input: Input) => input.f.trim() === "";
const remember = () => [];

export default function PlusieursVariablesPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="plusieurs-variables"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("pv.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const three = input.count === 3;
        const coordinate = (name: "a" | "b" | "c") => (
          <Field label={t(`pv.input.${name}`)}>
            <TextField mono value={input[name]} invalid={invalidField === name} aria-label={t(`pv.input.${name}`)} onChange={(value) => set({ [name]: value })} />
          </Field>
        );
        return (
          <div className={styles.inputGroup}>
            <div className={styles.inputRow}>
              <Segmented<string>
                size="s"
                label={t("pv.input.count")}
                value={String(input.count)}
                onChange={(count) => set({ count: Number(count) })}
                options={[
                  { value: "2", label: t("pv.count.two") },
                  { value: "3", label: t("pv.count.three") },
                ]}
              />
            </div>
            <ExpressionField variables={three ? ["x", "y", "z"] : ["x", "y"]} value={input.f} prefix={three ? "f(x, y, z) =" : "f(x, y) ="} label={t("pv.input.f")} onChange={(f) => set({ f })} />
            <span className={styles.inputLabel}>{t("pv.input.hint")}</span>
            <span className={styles.inputLabel}>{t("pv.input.point")}</span>
            <div className={styles.inputRow}>
              {coordinate("a")}
              {coordinate("b")}
              {three && coordinate("c")}
            </div>
          </div>
        );
      }}
      practice={{}}
    />
  );
}

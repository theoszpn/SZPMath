// Limites: the form is named, then the technique of the course, up to the asymptotes.
import examples from "../../../../content/fr/examples/limites.json";
import { Segmented } from "../../../components/Choice";
import { TextField } from "../../../components/Field";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Side = "both" | "-" | "+";
interface Input {
  f: string;
  g: string;
  a: string;
  side: Side;
}

const EMPTY: Input = { f: "", g: "", a: "", side: "both" };
const isBlank = (input: Input) => input.f.trim() === "" || input.a.trim() === "";
const remember = () => [];

export default function LimitesPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="limites"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("lm.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <div className={styles.inputGroup}>
          <ExpressionField variables={["x"]} value={input.f} prefix="f(x) =" label={t("lm.input.f")} onChange={(f) => set({ f })} />
          <span className={styles.inputLabel}>{t("lm.input.g")}</span>
          <ExpressionField variables={["x"]} value={input.g} prefix="g(x) =" label={t("lm.input.g")} onChange={(g) => set({ g })} />
          <span className={styles.inputLabel}>{t("lm.input.hint")}</span>
          <span className={styles.inputLabel}>{t("lm.input.a")}</span>
          <div className={styles.inputRow}>
            <TextField mono value={input.a} invalid={invalidField === "a"} aria-label={t("lm.input.a")} placeholder={t("lm.input.a.placeholder")} onChange={(a) => set({ a })} />
          </div>
          <div className={styles.inputRow}>
            <Segmented<Side>
              size="s"
              label={t("lm.input.side")}
              value={input.side}
              onChange={(side) => set({ side })}
              options={[
                { value: "both", label: t("lm.input.side.both") },
                { value: "-", label: t("lm.input.side.left") },
                { value: "+", label: t("lm.input.side.right") },
              ]}
            />
          </div>
        </div>
      )}
      practice={{}}
    />
  );
}

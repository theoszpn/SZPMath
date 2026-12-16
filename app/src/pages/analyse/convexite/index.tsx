// Convexité: the second derivative and its sign, convex and concave intervals, points d'inflexion.
import examples from "../../../../content/fr/examples/convexite.json";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

interface Input {
  f: string;
}

const EMPTY: Input = { f: "" };
const isBlank = (input: Input) => input.f.trim() === "";
const remember = () => [];

export default function ConvexitePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="convexite"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples}
      actionLabel={t("cv.action")}
      remember={remember}
      form={({ input, set }) => (
        <div className={styles.inputGroup}>
          <ExpressionField variables={["x"]} value={input.f} prefix="f(x) =" placeholder={t("cv.input.f.placeholder")} label={t("cv.input.f")} onChange={(f) => set({ f })} />
          <span className={styles.inputLabel}>{t("cv.input.hint")}</span>
        </div>
      )}
      practice={{}}
    />
  );
}

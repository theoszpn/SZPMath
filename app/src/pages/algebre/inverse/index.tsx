// Inverse: a square matrix and a method; the three methods share the trace shape and the practice flow.
import examples from "../../../../content/fr/examples/inverse.json";
import { Segmented } from "../../../components/Choice";
import { Tag } from "../../../components/Surface";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { MatrixField } from "../../MatrixField";
import { SolverPage } from "../../SolverPage";

type Method = "comatrice" | "systeme" | "gauss-jordan";
interface Input {
  matrix: string[][];
  method: Method;
}

const EMPTY: Input = { matrix: Array.from({ length: 3 }, () => ["", "", ""]), method: "comatrice" };
const isBlank = (input: Input) => input.matrix.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "matrix" as const, value: input.matrix }];

export default function InversePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="inverse"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("inverse.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <MatrixField field="matrix" label={t("inverse.input.matrix")} value={input.matrix} onChange={(matrix) => set({ matrix })} square minRows={2} maxRows={4} maxCols={4} invalidField={invalidField} />
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("inverse.input.method")}</span>
            <div className={styles.inputRow}>
              <Segmented<Method>
                label={t("inverse.input.method")}
                value={input.method}
                onChange={(method) => set({ method })}
                options={[
                  { value: "comatrice", label: t("inverse.method.comatrice") },
                  { value: "systeme", label: t("inverse.method.systeme") },
                  { value: "gauss-jordan", label: t("inverse.method.gauss-jordan") },
                ]}
              />
              {input.method === "gauss-jordan" && <Tag tone="note">{t("label.hors-programme")}</Tag>}
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}

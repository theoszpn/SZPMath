// Matrice de confusion: the four counts, or a list of real classes with predicted classes or
// probabilities; the matrix, its metrics and the comparison with the model that predicts one class.
import examples from "../../../../content/fr/examples/matrice-confusion.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Mode = "effectifs" | "classes" | "probabilites";
const CELLS = ["vn", "fp", "fn", "vp"] as const;
type Cell = (typeof CELLS)[number];
interface Input {
  mode: Mode;
  counts: Partial<Record<Cell, string>>;
  /** One row per observation: the real class, then the predicted class or the probability. */
  data: string[][];
  threshold: string;
}

const MAX_ROWS = 40;
const BLANK = Array.from({ length: 6 }, () => ["", ""]);
const EMPTY: Input = { mode: "effectifs", counts: {}, data: BLANK, threshold: "0,5" };
const isBlank = (input: Input) =>
  input.mode === "effectifs" ? CELLS.every((name) => !input.counts[name]?.trim()) : input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => (input.mode === "effectifs" ? [] : [{ type: "table" as const, value: input.data }]);

export default function MatriceConfusionPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="matrice-confusion"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("mc.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("mc.input.mode")}</span>
            <div className={styles.inputRow}>
              <Segmented<Mode>
                label={t("mc.input.mode")}
                value={input.mode}
                onChange={(mode) => set({ mode })}
                options={[
                  { value: "effectifs", label: t("mc.input.mode.effectifs") },
                  { value: "classes", label: t("mc.input.mode.classes") },
                  { value: "probabilites", label: t("mc.input.mode.probabilites") },
                ]}
              />
            </div>
          </div>
          {input.mode === "effectifs" ? (
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("mc.input.counts")}</span>
              {[CELLS.slice(0, 2), CELLS.slice(2)].map((pair) => (
                <div key={pair[0]} className={styles.inputRow}>
                  {pair.map((name) => (
                    <NumberField
                      key={name}
                      mono
                      prefix={<InlineMath latex={`\\mathrm{${name.toUpperCase()}} =`} />}
                      value={input.counts[name] ?? ""}
                      invalid={invalidField === `counts.${name}`}
                      aria-label={t(`mc.input.counts.${name.toUpperCase()}`)}
                      onChange={(value) => set({ counts: { ...input.counts, [name]: value } })}
                    />
                  ))}
                </div>
              ))}
            </div>
          ) : (
            <DataTableField
              field="data"
              label={t("mc.input.data")}
              hint={t(`mc.input.data.hint.${input.mode}`)}
              columns={[
                { key: "y", head: "y_i" },
                { key: "second", head: input.mode === "classes" ? "\\hat y_i" : "p_i" },
              ]}
              rows={input.data}
              onChange={(data) => set({ data })}
              minRows={1}
              maxRows={MAX_ROWS}
              invalidField={invalidField}
            />
          )}
          {input.mode === "probabilites" && (
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("mc.input.threshold")}</span>
              <div className={styles.inputRow}>
                <NumberField
                  mono
                  prefix={<InlineMath latex="s =" />}
                  value={input.threshold}
                  invalid={invalidField === "threshold"}
                  aria-label={t("mc.input.threshold")}
                  onChange={(threshold) => set({ threshold })}
                />
              </div>
            </div>
          )}
        </>
      )}
      practice={{}}
    />
  );
}

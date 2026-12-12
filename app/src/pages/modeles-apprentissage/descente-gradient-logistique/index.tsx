// Descente de gradient logistique: a table of observations with their classes, a learning rate
// and up to three iterations by hand; optionally a final model to evaluate.
import examples from "../../../../content/fr/examples/descente-gradient-logistique.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Count = "1" | "2";
type Iterations = "1" | "2" | "3";
interface Input {
  variables: number;
  /** One row per observation: the explanatory variables, then the real class. */
  data: string[][];
  /** β0 then one coefficient per variable; empty means zero. */
  start: string[];
  alpha: string;
  iterations: number;
  /** A final model to evaluate; all empty for none. */
  final: string[];
}

const MIN_ROWS = 2;
const MAX_ROWS = 10;
const blankRows = (variables: number, rows = 5) => Array.from({ length: rows }, () => Array.from({ length: variables + 1 }, () => ""));
const EMPTY: Input = { variables: 1, data: blankRows(1), start: ["", ""], alpha: "0,5", iterations: 1, final: ["", ""] };
const isBlank = (input: Input) => input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: input.data }];
const heads = (variables: number) => (variables === 1 ? ["x_i"] : Array.from({ length: variables }, (_, j) => `x_{i${j + 1}}`));
const fit = (values: string[] | undefined, length: number) => Array.from({ length }, (_, j) => values?.[j] ?? "");

function resize(input: Input, variables: number): Input {
  const data = input.data.map((row) => [...Array.from({ length: variables }, (_, j) => (j < input.variables ? (row[j] ?? "") : "")), row[input.variables] ?? ""]);
  return { ...input, variables, data, start: fit(input.start, variables + 1), final: fit(input.final, variables + 1) };
}

export default function DescenteGradientLogistiquePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="descente-gradient-logistique"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("dg.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const coefficients = (name: "start" | "final") => {
          const values = fit(input[name], input.variables + 1);
          return (
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t(`dg.input.${name}`)}</span>
              <div className={styles.inputRow}>
                {values.map((value, j) => (
                  <NumberField
                    key={j}
                    mono
                    prefix={<InlineMath latex={`\\beta_${j} =`} />}
                    value={value}
                    invalid={invalidField === `${name}.${j}`}
                    aria-label={t(`dg.input.${name}.value`, { index: String(j) })}
                    onChange={(next) => set({ [name]: values.map((previous, i) => (i === j ? next : previous)) })}
                  />
                ))}
              </div>
            </div>
          );
        };
        return (
          <>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("dg.input.variables")}</span>
              <div className={styles.inputRow}>
                <Segmented<Count>
                  label={t("dg.input.variables")}
                  value={String(input.variables) as Count}
                  onChange={(count) => set(resize(input, Number(count)))}
                  options={[
                    { value: "1", label: "1" },
                    { value: "2", label: "2" },
                  ]}
                />
              </div>
            </div>
            <DataTableField
              field="data"
              label={t("dg.input.data")}
              hint={t("dg.input.data.hint")}
              columns={[...heads(input.variables).map((head, j) => ({ key: `x${j}`, head })), { key: "y", head: "y_i" }]}
              rows={input.data}
              onChange={(data) => set({ data })}
              minRows={MIN_ROWS}
              maxRows={MAX_ROWS}
              invalidField={invalidField}
            />
            {coefficients("start")}
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("dg.input.alpha")}</span>
              <div className={styles.inputRow}>
                <NumberField
                  mono
                  prefix={<InlineMath latex="\alpha =" />}
                  value={input.alpha}
                  invalid={invalidField === "alpha"}
                  aria-label={t("dg.input.alpha")}
                  onChange={(alpha) => set({ alpha })}
                />
              </div>
            </div>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("dg.input.iterations")}</span>
              <div className={styles.inputRow}>
                <Segmented<Iterations>
                  label={t("dg.input.iterations")}
                  value={String(input.iterations) as Iterations}
                  onChange={(iterations) => set({ iterations: Number(iterations) })}
                  options={[
                    { value: "1", label: "1" },
                    { value: "2", label: "2" },
                    { value: "3", label: "3" },
                  ]}
                />
              </div>
            </div>
            {coefficients("final")}
          </>
        );
      }}
      practice={{}}
    />
  );
}

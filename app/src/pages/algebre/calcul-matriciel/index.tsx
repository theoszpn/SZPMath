// Calcul matriciel: sum, difference, scalar multiple, products, transpose and powers of matrices.
import examples from "../../../../content/fr/examples/calcul-matriciel.json";
import { Field, NumberField, Select } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { MatrixField } from "../../MatrixField";
import { SolverPage } from "../../SolverPage";

type Operation = "sum" | "difference" | "scalar" | "product" | "product-ba" | "transpose" | "power";

interface Input {
  operation: Operation;
  a: string[][];
  b: string[][];
  scalar: string;
  exponent: string | number;
}

const OPERATIONS: Operation[] = ["sum", "difference", "scalar", "product", "product-ba", "transpose", "power"];
const USES_B: Operation[] = ["sum", "difference", "product", "product-ba"];
const blank = (rows: number, cols: number) => Array.from({ length: rows }, () => Array.from({ length: cols }, () => ""));
const EMPTY: Input = { operation: "sum", a: blank(2, 2), b: blank(2, 2), scalar: "", exponent: "2" };
const empty = (grid: string[][]) => grid.every((row) => row.every((cell) => cell.trim() === ""));
const isBlank = (input: Input) => empty(input.a) && (!USES_B.includes(input.operation) || empty(input.b));
const remember = (input: Input) => [
  { type: "matrix" as const, value: input.a },
  ...(USES_B.includes(input.operation) ? [{ type: "matrix" as const, value: input.b }] : []),
];

export default function CalculMatricielPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="calcul-matriciel"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples}
      actionLabel={t("calcul.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("calcul.input.operation")}</span>
            <Select<Operation>
              label={t("calcul.input.operation")}
              value={input.operation}
              onChange={(operation) => set({ operation })}
              options={OPERATIONS.map((value) => ({ value, label: t(`calcul.op.${value}`) }))}
            />
          </div>
          <MatrixField field="a" label={t("calcul.input.a")} value={input.a} onChange={(a) => set({ a })} minRows={1} minCols={1} maxRows={6} maxCols={6} invalidField={invalidField} />
          {USES_B.includes(input.operation) && (
            <MatrixField field="b" label={t("calcul.input.b")} value={input.b} onChange={(b) => set({ b })} minRows={1} minCols={1} maxRows={6} maxCols={6} invalidField={invalidField} />
          )}
          {input.operation === "scalar" && (
            <Field label={t("calcul.input.scalar")}>
              <NumberField aria-label={t("calcul.input.scalar")} value={input.scalar} onChange={(scalar) => set({ scalar })} invalid={invalidField === "scalar"} />
            </Field>
          )}
          {input.operation === "power" && (
            <Field label={t("calcul.input.exponent")}>
              <NumberField aria-label={t("calcul.input.exponent")} value={String(input.exponent)} onChange={(exponent) => set({ exponent })} invalid={invalidField === "exponent"} />
            </Field>
          )}
        </>
      )}
      practice={{}}
    />
  );
}

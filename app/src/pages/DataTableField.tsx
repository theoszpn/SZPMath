// A data table in a page's form: its label, the history / copy / paste buttons (SPEC §8.6) and
// the shared data table input. Every page whose input is a table of observations uses this, so
// data typed on one page can be copied to another (and to or from a matrix field).
import { InputActions } from "../components/InputActions";
import { DataTableInput, type DataTableInputProps } from "../components/math/DataTableInput";
import { InlineMath } from "../components/math/tex";
import { gridToText, parseGrid } from "../components/math/MatrixInput";
import { MatrixPreview } from "../components/math/MatrixPreview";
import { pageTitleKey, visiblePages } from "../curriculum/registry";
import { t } from "../i18n";
import { useHistory } from "../state/records";
import { useStore } from "../state/store";
import styles from "../trace/Trace.module.css";

export interface DataTableFieldProps extends Omit<DataTableInputProps, "invalid"> {
  /** Name of this field in the solver's input, e.g. "data": an error on "data.1.2" marks that cell. */
  field: string;
  /** The field path the engine refused, if any. */
  invalidField?: string | null | undefined;
  /** A line of help under the table. */
  hint?: string;
}

const titleOf = (key: string) => {
  const entry = visiblePages.find((p) => `${p.module}/${p.id}` === key);
  return entry ? t(pageTitleKey(entry)) : key;
};

/** Brings any grid to the width of a table: missing cells are empty, extra columns are dropped. */
export function fitTable(grid: string[][], width: number, maxRows = 200): string[][] {
  return grid.slice(0, maxRows).map((row) => Array.from({ length: width }, (_, c) => row[c] ?? ""));
}

export function DataTableField({ field, invalidField, hint, ...input }: DataTableFieldProps) {
  const history = useHistory("table");
  const clipboard = useStore((s) => s.clipboard);
  const set = useStore((s) => s.set);
  const width = input.columns.length;

  const load = (grid: string[][]) => {
    const fitted = fitTable(grid, width, input.maxRows);
    if (fitted.length >= (input.minRows ?? 1)) input.onChange(fitted);
  };
  const copy = () => {
    set({ clipboard: { type: "matrix", value: input.rows } });
    void navigator.clipboard?.writeText(gridToText(input.rows)).catch(() => undefined);
  };
  const paste = async () => {
    if (clipboard?.type === "matrix") return load(clipboard.value as string[][]);
    const text = await navigator.clipboard?.readText().catch(() => "");
    if (text) load(parseGrid(text));
  };
  const prefix = `${field}.`;
  // `data.3.1` is a cell, `data.3` a whole row: its first cell is marked.
  const [refusedRow, refusedColumn = "0"] = invalidField?.startsWith(prefix) ? invalidField.slice(prefix.length).split(".") : [];
  const located = refusedRow !== undefined && /^\d+$/.test(refusedRow) && /^\d+$/.test(refusedColumn);
  const invalidCell = located ? `${refusedRow},${refusedColumn}` : undefined;
  const [before = "", after = ""] = t("ui.table.refused", { row: Number(refusedRow) + 1, name: "\u0000" }).split("\u0000");

  return (
    <div className={styles.inputGroup}>
      <span className={styles.inputLabel}>
        {input.label}
        <InputActions
          history={history.map((record) => ({ id: String(record.id), preview: <MatrixPreview rows={record.value as string[][]} />, source: titleOf(record.page) }))}
          onPick={(id) => {
            const record = history.find((r) => String(r.id) === id);
            if (record) load(record.value as string[][]);
          }}
          onCopy={copy}
          onPaste={() => void paste()}
        />
      </span>
      <DataTableInput {...input} invalid={invalidCell ? new Set([invalidCell]) : undefined} />
      {located && input.columns[Number(refusedColumn)] && (
        <span className={styles.inputError} data-testid="refused-cell">
          {before}
          <InlineMath latex={input.columns[Number(refusedColumn)]!.head} />
          {after}
        </span>
      )}
      {hint && <span className={styles.inputHint}>{hint}</span>}
    </div>
  );
}

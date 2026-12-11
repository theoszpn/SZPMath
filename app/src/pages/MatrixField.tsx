// A matrix in a page's form: its label, the history / copy / paste buttons (SPEC §8.6) and
// the shared matrix input. Every page that asks for a matrix uses this, so a matrix copied
// on one page pastes on any other.
import { InputActions } from "../components/InputActions";
import { gridToText, MatrixInput, parseGrid, type MatrixInputProps } from "../components/math/MatrixInput";
import { MatrixPreview } from "../components/math/MatrixPreview";
import { pageTitleKey, visiblePages } from "../curriculum/registry";
import { t } from "../i18n";
import { useHistory } from "../state/records";
import { useStore } from "../state/store";
import styles from "../trace/Trace.module.css";

export interface MatrixFieldProps extends Omit<MatrixInputProps, "invalid"> {
  /** Name of this field in the solver's input, e.g. "matrix": an error on "matrix.1.2" marks that cell. */
  field: string;
  /** The field path the engine refused, if any. */
  invalidField?: string | null | undefined;
}

const titleOf = (key: string) => {
  const entry = visiblePages.find((p) => `${p.module}/${p.id}` === key);
  return entry ? t(pageTitleKey(entry)) : key;
};

export function MatrixField({ field, invalidField, ...input }: MatrixFieldProps) {
  const history = useHistory("matrix");
  const clipboard = useStore((s) => s.clipboard);
  const set = useStore((s) => s.set);
  const { augmented = 0, maxRows = 6, maxCols = 7, square } = input;

  /** Brings any grid to a shape this field accepts. */
  const fit = (grid: string[][]): string[][] | undefined => {
    const rows = Math.min(grid.length, maxRows);
    const width = Math.max(0, ...grid.map((row) => row.length));
    const cols = square ? Math.min(rows, maxCols - augmented) + augmented : Math.min(width, maxCols);
    const height = square ? cols - augmented : rows;
    if (height < 1 || cols < 1 + augmented) return undefined;
    return Array.from({ length: height }, (_, r) => Array.from({ length: cols }, (_, c) => grid[r]?.[c] ?? ""));
  };
  const load = (grid: string[][]) => {
    const fitted = fit(grid);
    if (fitted) input.onChange(fitted);
  };
  const copy = () => {
    set({ clipboard: { type: "matrix", value: input.value } });
    void navigator.clipboard?.writeText(gridToText(input.value)).catch(() => undefined);
  };
  const paste = async () => {
    if (clipboard?.type === "matrix") return load(clipboard.value as string[][]);
    const text = await navigator.clipboard?.readText().catch(() => "");
    if (text) load(parseGrid(text));
  };
  const prefix = `${field}.`;
  const invalidCell = invalidField?.startsWith(prefix) ? invalidField.slice(prefix.length).replace(".", ",") : undefined;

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
      <MatrixInput {...input} invalid={invalidCell ? new Set([invalidCell]) : undefined} />
    </div>
  );
}

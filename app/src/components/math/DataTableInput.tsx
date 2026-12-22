// The one data table input: raw series, value-count tables, classes, paired data.
import { Plus, X } from "lucide-react";
import { useEffect, useRef, type ClipboardEvent, type KeyboardEvent } from "react";
import { t } from "../../i18n";
import { Button, IconButton } from "../Button";
import { InlineMath } from "./tex";
import { looksLikeEntry, parseGrid } from "./MatrixInput";
import styles from "./Inputs.module.css";

export interface DataColumn {
  key: string;
  /** LaTeX heading, e.g. `x_i`, `n_i`, `[a_i ; b_i[`. */
  head: string;
}

export interface DataTableInputProps {
  columns: DataColumn[];
  rows: string[][];
  onChange: (rows: string[][]) => void;
  minRows?: number;
  maxRows?: number;
  label: string;
  /** Cells the engine refused, as `row,column`. */
  invalid?: Set<string>;
  /** Cells hold words as well as numbers (a class, a modality): nothing is flagged while typing. */
  free?: boolean;
}

export function DataTableInput({ columns, rows, onChange, minRows = 1, maxRows = 200, label, invalid, free }: DataTableInputProps) {
  const body = useRef<HTMLTableSectionElement>(null);
  const width = columns.length;
  const blank = () => Array.from({ length: width }, () => "");
  // A refused cell can be far from the button that ran the engine: bring it into view (after the page has shown its message).
  const refused = invalid ? [...invalid][0] : undefined;
  useEffect(() => {
    if (!refused) return;
    const timer = window.setTimeout(() => body.current?.querySelector<HTMLInputElement>(`[data-cell="${refused}"]`)?.scrollIntoView({ block: "center", inline: "nearest" }), 0);
    return () => window.clearTimeout(timer);
  }, [refused]);
  const focus = (r: number, c: number) => body.current?.querySelector<HTMLInputElement>(`[data-cell="${r},${c}"]`)?.focus();
  const setCell = (r: number, c: number, text: string) => onChange(rows.map((row, i) => (i === r ? row.map((cell, j) => (j === c ? text : cell)) : row)));

  const onKeyDown = (event: KeyboardEvent<HTMLInputElement>, r: number, c: number) => {
    if (event.key === "ArrowUp" && r > 0) focus(r - 1, c);
    else if (event.key === "ArrowDown" && r < rows.length - 1) focus(r + 1, c);
    else if (event.key === "Enter") {
      if (r === rows.length - 1 && rows.length < maxRows) onChange([...rows, blank()]);
      requestAnimationFrame(() => focus(r + 1, c));
    } else return;
    event.preventDefault();
  };

  const onPaste = (event: ClipboardEvent<HTMLInputElement>, r: number, c: number) => {
    const text = event.clipboardData.getData("text");
    if (!/[\t\n;]/.test(text)) return;
    event.preventDefault();
    let pasted = parseGrid(text);
    // A single line of numbers pasted into a one-column table is a list of observations.
    if (width === 1 && pasted.length === 1) pasted = pasted[0]!.map((value) => [value]);
    const next = rows.map((row) => [...row]);
    while (next.length < Math.min(maxRows, r + pasted.length)) next.push(blank());
    pasted.forEach((row, i) => row.forEach((cell, j) => {
      if (next[r + i] && c + j < width) next[r + i]![c + j] = cell;
    }));
    onChange(next);
  };

  return (
    <div className={styles.dataTable}>
      <table aria-label={label}>
        <thead>
          <tr>
            <th className={styles.gutter} />
            {columns.map((column) => (
              <th key={column.key}><InlineMath latex={column.head} /></th>
            ))}
            <th className={styles.gutter} />
          </tr>
        </thead>
        <tbody ref={body}>
          {rows.map((row, r) => (
            <tr key={r}>
              <td className={styles.gutter}>{r + 1}</td>
              {row.map((cell, c) => (
                <td key={c}>
                  <input
                    data-cell={`${r},${c}`}
                    className={styles.dataInput}
                    value={cell}
                    spellCheck={false}
                    autoComplete="off"
                    aria-label={t("ui.table.cell", { row: r + 1, col: c + 1 })}
                    aria-invalid={invalid?.has(`${r},${c}`) || (!free && !looksLikeEntry(cell)) || undefined}
                    onChange={(event) => setCell(r, c, event.target.value)}
                    onKeyDown={(event) => onKeyDown(event, r, c)}
                    onPaste={(event) => onPaste(event, r, c)}
                  />
                </td>
              ))}
              <td className={styles.gutter}>
                <IconButton size="s" label={t("ui.table.removeRow")} disabled={rows.length <= minRows} onClick={() => onChange(rows.filter((_, i) => i !== r))}>
                  <X />
                </IconButton>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <Button variant="ghost" size="s" icon={<Plus />} disabled={rows.length >= maxRows} onClick={() => onChange([...rows, blank()])}>
        {t("ui.table.addRow")}
      </Button>
      {rows.length >= maxRows && <span className={styles.tableLimit} role="status">{t("ui.table.maxRows", { max: maxRows })}</span>}
    </div>
  );
}

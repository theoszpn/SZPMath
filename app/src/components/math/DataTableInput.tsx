// The one data table input: raw series, value-count tables, classes, paired data.
import { Plus, X } from "lucide-react";
import { useEffect, useId, useRef, type ClipboardEvent, type CSSProperties, type KeyboardEvent } from "react";
import { t } from "../../i18n";
import { Button, IconButton } from "../Button";
import { NamedMath } from "./Display";
import { InlineMath, plainMath } from "./tex";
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
  // Each cell is described by the heading of its column, on top of its row and column numbers.
  const heads = useId();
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

  const remove = (r: number) => {
    if (rows.length <= minRows) return;
    onChange(rows.filter((_, i) => i !== r));
    // The keyboard stays in the table, on the row that took the place of the removed one.
    const active = document.activeElement;
    const c = active instanceof HTMLElement && body.current?.contains(active) ? Number(active.dataset.cell?.split(",")[1] ?? 0) : undefined;
    if (c !== undefined) requestAnimationFrame(() => focus(Math.min(r, rows.length - 2), c));
  };

  const onKeyDown = (event: KeyboardEvent<HTMLInputElement>, r: number, c: number) => {
    const input = event.currentTarget;
    const atStart = input.selectionStart === 0 && input.selectionEnd === 0;
    const atEnd = input.selectionStart === input.value.length;
    if (event.key === "ArrowUp" && r > 0) focus(r - 1, c);
    else if (event.key === "ArrowDown" && r < rows.length - 1) focus(r + 1, c);
    else if (event.key === "ArrowLeft" && atStart && c > 0) focus(r, c - 1);
    else if (event.key === "ArrowRight" && atEnd && c < width - 1) focus(r, c + 1);
    // The buttons that remove a row are out of the Tab order: this is their keyboard way.
    else if (event.key === "Delete" && (event.ctrlKey || event.metaKey) && rows.length > minRows) remove(r);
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
      {/* Many rows scroll inside this box, under their headings: the buttons below stay in view. */}
      <div className={styles.dataScroll} data-testid="table-scroll" data-scroll>
      <table aria-label={label} style={{ "--columns": width } as CSSProperties}>
        <thead>
          <tr>
            <td className={styles.gutter} />
            {columns.map((column, c) =>
              plainMath(column.head) ? (
                <th key={column.key} id={`${heads}-${c}`} scope="col"><NamedMath name={plainMath(column.head)}><InlineMath latex={column.head} /></NamedMath></th>
              ) : (
                <td key={column.key} />
              ),
            )}
            <td className={styles.gutter} />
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
                    aria-describedby={`${heads}-${c}`}
                    aria-keyshortcuts="Control+Delete"
                    aria-invalid={invalid?.has(`${r},${c}`) || (!free && !looksLikeEntry(cell)) || undefined}
                    onChange={(event) => setCell(r, c, event.target.value)}
                    onKeyDown={(event) => onKeyDown(event, r, c)}
                    onPaste={(event) => onPaste(event, r, c)}
                  />
                </td>
              ))}
              <td className={styles.gutter}>
                <IconButton size="s" tabIndex={-1} label={t("ui.table.removeRow")} disabled={rows.length <= minRows} onClick={() => remove(r)}>
                  <X />
                </IconButton>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
      <Button variant="ghost" size="s" icon={<Plus />} disabled={rows.length >= maxRows} onClick={() => onChange([...rows, blank()])}>
        {t("ui.table.addRow")}
      </Button>
      {rows.length >= maxRows && <span className={styles.tableLimit} role="status">{t("ui.table.maxRows", { max: maxRows })}</span>}
    </div>
  );
}

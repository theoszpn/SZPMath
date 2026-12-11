// The one matrix input (also used for vectors and contingency tables).
import { Minus, Plus } from "lucide-react";
import { useRef, type ClipboardEvent, type KeyboardEvent } from "react";
import { t } from "../../i18n";
import { IconButton } from "../Button";
import { InlineMath } from "./tex";
import styles from "./Inputs.module.css";

/** Cheap check while typing; the engine is the authority when solving. */
export function looksLikeEntry(text: string): boolean {
  return /^\s*[-+]?\s*(\d+([.,]\d+)?(\s*\/\s*\d+([.,]\d+)?)?|[0-9a-zA-Z+\-*/^().,\s]+)?\s*$/.test(text);
}

/** Tab- or semicolon-separated text (as copied from a spreadsheet) to rows of cells. */
export function parseGrid(text: string): string[][] {
  return text
    .replace(/\r/g, "")
    .split("\n")
    .filter((line, i, lines) => line.trim() !== "" || i < lines.length - 1)
    .map((line) => line.split(/\t|;/).map((cell) => cell.trim()));
}

export function gridToText(rows: string[][]): string {
  return rows.map((row) => row.join("\t")).join("\n");
}

export interface MatrixInputProps {
  value: string[][];
  onChange: (value: string[][]) => void;
  /** Number of right-hand-side columns shown after the separator. */
  augmented?: number;
  /** LaTeX above the columns. */
  colHeads?: string[];
  resizable?: boolean;
  minRows?: number;
  maxRows?: number;
  minCols?: number;
  maxCols?: number;
  /** "row,col" keys of entries the engine refused. */
  invalid?: Set<string>;
  label: string;
}

function resize(value: string[][], rows: number, cols: number): string[][] {
  return Array.from({ length: rows }, (_, r) => Array.from({ length: cols }, (_, c) => value[r]?.[c] ?? ""));
}

export function MatrixInput({ value, onChange, augmented = 0, colHeads, resizable = true, minRows = 1, maxRows = 6, minCols = 1, maxCols = 7, invalid, label }: MatrixInputProps) {
  const rows = value.length;
  const cols = value[0]?.length ?? 0;
  const split = augmented > 0 ? cols - augmented : -1;
  const grid = useRef<HTMLDivElement>(null);
  // Columns of the coefficients, then (for an augmented matrix) a separator and the right-hand sides.
  const template = {
    gridTemplateColumns: split > 0 ? `repeat(${split}, var(--cell)) var(--space-2) repeat(${augmented}, var(--cell))` : `repeat(${cols}, var(--cell))`,
  };
  const column = (c: number) => (split > 0 && c >= split ? c + 2 : c + 1);
  const fixedCols = minCols === maxCols;

  const setCell = (r: number, c: number, text: string) => onChange(value.map((row, i) => (i === r ? row.map((cell, j) => (j === c ? text : cell)) : row)));
  const focus = (r: number, c: number) => grid.current?.querySelector<HTMLInputElement>(`[data-cell="${r},${c}"]`)?.focus();

  const onKeyDown = (event: KeyboardEvent<HTMLInputElement>, r: number, c: number) => {
    const input = event.currentTarget;
    const atStart = input.selectionStart === 0 && input.selectionEnd === 0;
    const atEnd = input.selectionStart === input.value.length;
    if (event.key === "ArrowUp" && r > 0) focus(r - 1, c);
    else if ((event.key === "ArrowDown" || event.key === "Enter") && r < rows - 1) focus(r + 1, c);
    else if (event.key === "ArrowLeft" && atStart && c > 0) focus(r, c - 1);
    else if (event.key === "ArrowRight" && atEnd && c < cols - 1) focus(r, c + 1);
    else return;
    event.preventDefault();
  };

  const onPaste = (event: ClipboardEvent<HTMLInputElement>, r: number, c: number) => {
    const text = event.clipboardData.getData("text");
    if (!/[\t\n;]/.test(text)) return;
    event.preventDefault();
    const pasted = parseGrid(text);
    const width = Math.max(...pasted.map((row) => row.length));
    const nextRows = resizable ? Math.min(maxRows, Math.max(rows, r + pasted.length)) : rows;
    const nextCols = resizable ? Math.min(maxCols, Math.max(cols, c + width)) : cols;
    const next = resize(value, nextRows, nextCols);
    pasted.forEach((row, i) => row.forEach((cell, j) => {
      if (next[r + i]?.[c + j] !== undefined) next[r + i]![c + j] = cell;
    }));
    onChange(next);
  };

  return (
    <div className={styles.matrixInput}>
      {colHeads && (
        <div className={styles.heads} style={template}>
          {colHeads.map((head, c) => (
            <span key={c} style={{ gridColumn: column(c) }}><InlineMath latex={head} /></span>
          ))}
        </div>
      )}
      <div className={styles.paren}>
      <div ref={grid} className={styles.grid} style={template} role="grid" aria-label={label}>
        {split > 0 && <span className={styles.bar} style={{ gridColumn: split + 1, gridRow: `1 / span ${rows}` }} aria-hidden />}
        {value.map((row, r) =>
          row.map((cell, c) => (
            <input
              key={`${r},${c}`}
              data-cell={`${r},${c}`}
              className={styles.cellInput}
              style={{ gridColumn: column(c), gridRow: r + 1 }}
              value={cell}
              placeholder="0"
              spellCheck={false}
              autoComplete="off"
              aria-label={t("ui.matrix.cell", { row: r + 1, col: c + 1 })}
              aria-invalid={!looksLikeEntry(cell) || invalid?.has(`${r},${c}`) || undefined}
              onChange={(event) => setCell(r, c, event.target.value)}
              onKeyDown={(event) => onKeyDown(event, r, c)}
              onPaste={(event) => onPaste(event, r, c)}
              onFocus={(event) => event.currentTarget.select()}
            />
          )),
        )}
      </div>
      </div>
      {resizable && (
        <div className={styles.sizeControls}>
          <span className={styles.sizeGroup}>
            {t("ui.matrix.rows")}
            <IconButton size="s" label={t("ui.matrix.removeRow")} disabled={rows <= minRows} onClick={() => onChange(resize(value, rows - 1, cols))}><Minus /></IconButton>
            <span className={styles.sizeCount}>{rows}</span>
            <IconButton size="s" label={t("ui.matrix.addRow")} disabled={rows >= maxRows} onClick={() => onChange(resize(value, rows + 1, cols))}><Plus /></IconButton>
          </span>
          {!fixedCols && <span className={styles.sizeGroup}>
            {t("ui.matrix.cols")}
            <IconButton size="s" label={t("ui.matrix.removeCol")} disabled={cols <= minCols + augmented} onClick={() => onChange(value.map((row) => row.filter((_, c) => c !== cols - augmented - 1)))}><Minus /></IconButton>
            <span className={styles.sizeCount}>{cols - augmented}</span>
            <IconButton size="s" label={t("ui.matrix.addCol")} disabled={cols >= maxCols} onClick={() => onChange(value.map((row) => [...row.slice(0, cols - augmented), "", ...row.slice(cols - augmented)]))}><Plus /></IconButton>
          </span>}
        </div>
      )}
    </div>
  );
}

/** A column vector: the matrix input with a single column. */
export function VectorInput(props: { value: string[]; onChange: (value: string[]) => void; label: string; maxRows?: number }) {
  return (
    <MatrixInput
      value={props.value.map((x) => [x])}
      onChange={(next) => props.onChange(next.map((row) => row[0] ?? ""))}
      label={props.label}
      minCols={1}
      maxCols={1}
      maxRows={props.maxRows ?? 6}
    />
  );
}

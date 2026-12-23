// The one matrix input (also used for vectors and contingency tables).
import { Grid2x2 } from "lucide-react";
import { useEffect, useRef, useState, type ClipboardEvent, type KeyboardEvent } from "react";
import { t } from "../../i18n";
import { cx } from "../cx";
import { Popover } from "../Surface";
import { InlineMath } from "./tex";
import styles from "./Inputs.module.css";

/** Cheap check while typing; the engine is the authority when solving. */
export function looksLikeEntry(text: string): boolean {
  // As in the engine, two numbers need a sign between them.
  if (/\d[.,]?\s+[.,]?\d/.test(text)) return false;
  return /^\s*[-+−]?\s*(\d+([.,]\d+)?(\s*\/\s*\d+([.,]\d+)?)?|[0-9a-zA-Z+\-*/^().,\s√π²³×·÷−|]+)?\s*$/.test(text);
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
  /** A colour name for each column (`data-tone`), e.g. the colour of the basis vector it is the image of. */
  colTones?: string[];
  resizable?: boolean;
  /** Keeps as many coefficient columns as rows. */
  square?: boolean;
  minRows?: number;
  maxRows?: number;
  minCols?: number;
  maxCols?: number;
  /** "row,col" keys of entries the engine refused. */
  invalid?: Set<string>;
  label: string;
}

/** A small field for one dimension: type a number, or use the arrow keys. */
function SizeField(props: { label: string; value: number; limits: [number, number]; onChange: (value: number) => void }) {
  const [text, setText] = useState(String(props.value));
  useEffect(() => setText(String(props.value)), [props.value]);
  const apply = (raw: string) => {
    const parsed = Number.parseInt(raw, 10);
    if (Number.isNaN(parsed)) return;
    const next = Math.min(props.limits[1], Math.max(props.limits[0], parsed));
    if (next !== props.value) props.onChange(next);
  };
  return (
    <label className={styles.sizeField}>
      {props.label}
      <input
        value={text}
        inputMode="numeric"
        aria-label={props.label}
        onFocus={(event) => event.currentTarget.select()}
        onChange={(event) => { setText(event.target.value); apply(event.target.value); }}
        onBlur={() => setText(String(props.value))}
        onKeyDown={(event) => {
          const step = event.key === "ArrowUp" ? 1 : event.key === "ArrowDown" ? -1 : 0;
          if (step) { event.preventDefault(); apply(String(props.value + step)); }
        }}
      />
    </label>
  );
}

/** The size of a matrix: a small button showing it, opening a grid to click and fields to type. */
function SizePicker(props: { rows: number; cols: number; rowLimits: [number, number]; colLimits?: [number, number] | undefined; square?: boolean; onChange: (rows: number, cols: number) => void }) {
  const [open, setOpen] = useState(false);
  const [hover, setHover] = useState<[number, number]>();
  const anchor = useRef<HTMLButtonElement>(null);
  const maxRows = props.rowLimits[1];
  const maxCols = props.colLimits?.[1] ?? 1;
  const [shownRows, shownCols] = hover ?? [props.rows, props.cols];
  const text = props.colLimits || props.square ? t("ui.matrix.size", { rows: props.rows, cols: props.square ? props.rows : props.cols }) : String(props.rows);
  return (
    <>
      <button ref={anchor} type="button" className={cx(styles.sizeButton, open && styles.sizeButtonOpen)} aria-label={t("ui.matrix.resize.current", { size: text })} title={t("ui.matrix.resize")} onClick={() => setOpen(!open)}>
        <Grid2x2 aria-hidden />
        {text}
      </button>
      <Popover open={open} onClose={() => setOpen(false)} anchor={anchor.current} label={t("ui.matrix.resize")}>
        <div className={styles.sizePopover}>
          <div className={styles.sizeGrid} style={{ gridTemplateColumns: `repeat(${maxCols}, var(--space-4))` }} onMouseLeave={() => setHover(undefined)}>
            {Array.from({ length: maxRows * maxCols }, (_, i) => {
              const r = Math.floor(i / maxCols) + 1;
              const c = (i % maxCols) + 1;
              const allowed = r >= props.rowLimits[0] && c >= (props.colLimits?.[0] ?? 1);
              return (
                <button
                  key={i}
                  type="button"
                  className={styles.sizeCell}
                  data-on={(r <= shownRows && c <= shownCols) || undefined}
                  disabled={!allowed}
                  aria-label={t("ui.matrix.size", { rows: r, cols: c })}
                  onMouseEnter={() => setHover([r, c])}
                  onClick={() => { props.onChange(r, c); setOpen(false); }}
                />
              );
            })}
          </div>
          <div className={styles.sizeFields}>
            <SizeField label={t("ui.matrix.rows")} value={props.rows} limits={props.rowLimits} onChange={(next) => props.onChange(next, props.cols)} />
            {props.colLimits && <SizeField label={t("ui.matrix.cols")} value={props.cols} limits={props.colLimits} onChange={(next) => props.onChange(props.rows, next)} />}
          </div>
        </div>
      </Popover>
    </>
  );
}

function resize(value: string[][], rows: number, cols: number): string[][] {
  return Array.from({ length: rows }, (_, r) => Array.from({ length: cols }, (_, c) => value[r]?.[c] ?? ""));
}

export function MatrixInput({ value, onChange, augmented = 0, colHeads, colTones, resizable = true, square = false, minRows = 1, maxRows = 6, minCols = 1, maxCols = 7, invalid, label }: MatrixInputProps) {
  const rows = value.length;
  const cols = value[0]?.length ?? 0;
  const split = augmented > 0 ? cols - augmented : -1;
  const grid = useRef<HTMLDivElement>(null);
  // Columns of the coefficients, then (for an augmented matrix) a separator and the right-hand sides.
  const template = {
    gridTemplateColumns: split > 0 ? `repeat(${split}, var(--cell)) var(--space-2) repeat(${augmented}, var(--cell))` : `repeat(${cols}, var(--cell))`,
  };
  const column = (c: number) => (split > 0 && c >= split ? c + 2 : c + 1);
  const fixedCols = square || minCols === maxCols;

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
            <span key={c} style={{ gridColumn: column(c) }} data-tone={colTones?.[c]}><InlineMath latex={head} /></span>
          ))}
        </div>
      )}
      <div className={styles.paren}>
      <div ref={grid} className={styles.grid} style={template} role="group" aria-label={label}>
        {split > 0 && <span className={styles.bar} style={{ gridColumn: split + 1, gridRow: `1 / span ${rows}` }} aria-hidden />}
        {value.map((row, r) =>
          row.map((cell, c) => (
            <input
              key={`${r},${c}`}
              data-cell={`${r},${c}`}
              data-tone={colTones?.[c]}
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
        <SizePicker
          rows={rows}
          cols={cols - augmented}
          rowLimits={[minRows, maxRows]}
          colLimits={fixedCols ? undefined : [minCols, maxCols - augmented]}
          square={square}
          onChange={(nextRows, pickedCols) => {
            // Coefficient columns are added or removed before the right-hand sides.
            const body = cols - augmented;
            const nextCols = square ? nextRows : pickedCols;
            onChange(
              Array.from({ length: nextRows }, (_, r) => [
                ...Array.from({ length: nextCols }, (_, c) => (c < body ? (value[r]?.[c] ?? "") : "")),
                ...Array.from({ length: augmented }, (_, k) => value[r]?.[body + k] ?? ""),
              ]),
            );
          }}
        />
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

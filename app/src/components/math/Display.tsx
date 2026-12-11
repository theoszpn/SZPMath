// Mathematical display components shared by every explanation.
import { Info, Lightbulb, Shuffle, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";
import { cx } from "../cx";
import { InlineMath, tex } from "./tex";
import styles from "./Math.module.css";

/** Fixed highlight roles (SPEC §9.2): the same colour means the same thing in every module. */
export type HighlightRole = "pivot" | "target" | "changed" | "result" | "rejected";

export interface MatrixHighlight {
  cells?: { row: number; col: number; role: HighlightRole }[];
  rows?: { row: number; role: HighlightRole }[];
  cols?: { col: number; role: HighlightRole }[];
}

export interface MatrixDisplayProps {
  /** LaTeX of each entry. */
  rows: string[][];
  /** Draws the separator of an augmented matrix before the last `augmented` columns. */
  augmented?: number;
  highlight?: MatrixHighlight;
  /** LaTeX written to the right of each row, e.g. the row operation that produced it. */
  rowNotes?: (string | null)[];
  /** LaTeX above each column, e.g. the unknowns. */
  colHeads?: string[];
  onCellClick?: (row: number, col: number) => void;
  size?: "m" | "s";
  /** Vertical bars instead of parentheses: the writing of a determinant. */
  delimiter?: "paren" | "bars";
}

function roleOf(h: MatrixHighlight | undefined, r: number, c: number): HighlightRole | undefined {
  return (
    h?.cells?.find((x) => x.row === r && x.col === c)?.role ??
    h?.rows?.find((x) => x.row === r)?.role ??
    h?.cols?.find((x) => x.col === c)?.role
  );
}

/** The one matrix display: parentheses, optional augmented bar, highlights, row notes. */
/** Roughly how many characters wide an entry is once typeset, so that columns fit long entries. */
function visualLength(latex: string): number {
  return latex
    .replace(/\\htmlData\{[^}]*\}/g, "")
    .replace(/\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}/g, (_, top: string, bottom: string) => (top.length >= bottom.length ? top : bottom))
    .replace(/\\[a-zA-Z]+|[{}_^\s]/g, "").length;
}

export function MatrixDisplay({ rows, augmented = 0, highlight, rowNotes, colHeads, onCellClick, size = "m", delimiter = "paren" }: MatrixDisplayProps) {
  const cols = rows[0]?.length ?? 0;
  const split = augmented > 0 ? cols - augmented : -1;
  // Each column is as wide as its own longest entry needs, and never narrower than a cell.
  const columns = Array.from({ length: cols }, (_, c) => `max(var(--m-cell), calc(${Math.max(1, ...rows.map((row) => visualLength(row[c] ?? "")))} * 1.25ch + var(--space-3)))`).join(" ");
  return (
    <div className={cx(styles.matrixWrap, size === "s" && styles.small)} style={{ "--m-columns": columns } as React.CSSProperties}>
      <div className={styles.matrixColumn}>
        {colHeads && (
          <div className={styles.heads} style={{ "--cols": cols } as React.CSSProperties}>
            {colHeads.map((head, c) => (
              <span key={c} className={cx(styles.head, c === split && styles.afterBar)}>
                <InlineMath latex={head} />
              </span>
            ))}
          </div>
        )}
        <div className={cx(styles.matrix, delimiter === "bars" && styles.bars)} style={{ "--cols": cols } as React.CSSProperties} role="table">
          {rows.map((row, r) => (
            <div key={r} role="row" className={styles.matrixRow}>
              {row.map((cell, c) => {
                const role = roleOf(highlight, r, c);
                return (
                  <span
                    key={c}
                    role="cell"
                    className={cx(styles.cell, c === split && styles.afterBar, onCellClick && styles.clickable)}
                    data-role={role}
                    onClick={onCellClick ? () => onCellClick(r, c) : undefined}
                    dangerouslySetInnerHTML={{ __html: tex(cell) }}
                  />
                );
              })}
            </div>
          ))}
        </div>
      </div>
      {rowNotes && (
        <div className={cx(styles.notes, colHeads && styles.notesWithHeads)}>
          {rowNotes.map((note, r) => (
            <span key={r} className={styles.note}>
              {note && <InlineMath latex={note} />}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

/** A system written with a brace, as in exams. `rows` holds the aligned LaTeX pieces of each equation. */
export function SystemDisplay(props: { rows: string[][]; labels?: (string | null)[] }) {
  const cols = props.rows[0]?.length ?? 0;
  const body = props.rows
    .map((row, r) => [...row, props.labels?.[r] ? `\\qquad ${props.labels[r]}` : ""].join(" & "))
    .join(" \\\\[0.35em] ");
  const latex = `\\left\\{\\begin{array}{${"r".repeat(cols)}l} ${body} \\end{array}\\right.`;
  return <div className={styles.block} dangerouslySetInnerHTML={{ __html: tex(latex, true) }} />;
}

export interface VariationTableProps {
  labels: { x: string; derivative: string; func: string };
  /** Remarkable abscissas, left to right, including the bounds. */
  points: { x: string; derivative?: "zero" | "undefined" | "none"; value?: string; forbidden?: boolean }[];
  /** One entry per interval between consecutive points. */
  intervals: { sign: "+" | "-"; direction: "up" | "down" }[];
}

/** Tableau de variations: x, sign of the derivative, arrows of the function. */
export function VariationTable({ labels, points, intervals }: VariationTableProps) {
  const columns = points.length * 2 - 1;
  const at = (i: number) => (i % 2 === 0 ? points[i / 2] : undefined);
  const between = (i: number) => (i % 2 === 1 ? intervals[(i - 1) / 2] : undefined);
  const indexes = Array.from({ length: columns }, (_, i) => i);
  return (
    <div className={styles.variation} style={{ "--cols": columns } as React.CSSProperties} role="table">
      <div className={styles.vRow} role="row">
        <span className={styles.vLabel}><InlineMath latex={labels.x} /></span>
        {indexes.map((i) => (
          <span key={i} className={styles.vCell}>{at(i) && <InlineMath latex={at(i)!.x} />}</span>
        ))}
      </div>
      <div className={styles.vRow} role="row">
        <span className={styles.vLabel}><InlineMath latex={labels.derivative} /></span>
        {indexes.map((i) => {
          const point = at(i);
          const interval = between(i);
          return (
            <span key={i} className={cx(styles.vCell, point?.forbidden && styles.forbidden)}>
              {interval ? <InlineMath latex={interval.sign === "+" ? "+" : "-"} /> : point?.derivative === "zero" ? <InlineMath latex="0" /> : null}
            </span>
          );
        })}
      </div>
      <div className={cx(styles.vRow, styles.vTall)} role="row">
        <span className={styles.vLabel}><InlineMath latex={labels.func} /></span>
        {indexes.map((i) => {
          const point = at(i);
          const interval = between(i);
          if (interval) {
            const up = interval.direction === "up";
            return (
              <span key={i} className={cx(styles.vCell, styles.vArrow)}>
                <svg viewBox="0 0 80 48" aria-hidden>
                  <line x1="6" y1={up ? 42 : 6} x2="74" y2={up ? 6 : 42} />
                  <polyline points={up ? "66,6 74,6 71,13.5" : "66,42 74,42 71,34.5"} />
                </svg>
              </span>
            );
          }
          const before = intervals[i / 2 - 1]?.direction;
          const after = intervals[i / 2]?.direction;
          const high = before === "up" || (before === undefined && after === "down");
          return (
            <span key={i} className={cx(styles.vCell, point?.forbidden && styles.forbidden, high ? styles.vHigh : styles.vLow)}>
              {point?.value && <InlineMath latex={`\\displaystyle ${point.value}`} />}
            </span>
          );
        })}
      </div>
    </div>
  );
}

export interface DataTableDisplayProps {
  /** Column headings: LaTeX, or ready content. */
  columns: (string | ReactNode)[];
  /** Cells: LaTeX, or ready content. */
  rows: (string | ReactNode)[][];
  /** A final row set apart, e.g. totals. */
  footer?: string[];
  highlight?: { row: number; col?: number; role: HighlightRole }[];
  /** Numbers are aligned to the right (default); a table of notation and words reads better from the left. */
  align?: "end" | "start";
}

export function DataTableDisplay({ columns, rows, footer, highlight, align = "end" }: DataTableDisplayProps) {
  const role = (r: number, c: number) => highlight?.find((h) => h.row === r && (h.col === undefined || h.col === c))?.role;
  return (
    <table className={styles.table} data-align={align}>
      <thead>
        <tr>{columns.map((column, c) => (typeof column === "string" ? <th key={c} dangerouslySetInnerHTML={{ __html: tex(column) }} /> : <th key={c}>{column}</th>))}</tr>
      </thead>
      <tbody>
        {rows.map((row, r) => (
          <tr key={r}>
            {row.map((cell, c) => (typeof cell === "string" ? <td key={c} data-role={role(r, c)} dangerouslySetInnerHTML={{ __html: tex(cell) }} /> : <td key={c} data-role={role(r, c)}>{cell}</td>))}
          </tr>
        ))}
      </tbody>
      {footer && (
        <tfoot>
          <tr>{footer.map((cell, c) => <td key={c} dangerouslySetInnerHTML={{ __html: tex(cell) }} />)}</tr>
        </tfoot>
      )}
    </table>
  );
}

/** A named formula or theorem being applied. */
export function RuleBox(props: { name: ReactNode; latex: string }) {
  return (
    <div className={styles.rule}>
      <span className={styles.ruleName}>{props.name}</span>
      <span dangerouslySetInnerHTML={{ __html: tex(props.latex, true) }} />
    </div>
  );
}

const CALLOUT_ICON = { remark: Info, alternative: Shuffle, warning: TriangleAlert, tip: Lightbulb };

/** A side note in an explanation: remark, alternative method, warning, tip. */
export function Callout(props: { tone: keyof typeof CALLOUT_ICON; children: ReactNode }) {
  const Icon = CALLOUT_ICON[props.tone];
  return (
    <div className={styles.callout} data-tone={props.tone}>
      <Icon aria-hidden />
      <div>{props.children}</div>
    </div>
  );
}

/** The conclusion of a derivation. */
export function ResultBox(props: { children: ReactNode; tone?: "result" | "rejected" }) {
  return (
    <div className={styles.result} data-tone={props.tone ?? "result"}>
      {props.children}
    </div>
  );
}

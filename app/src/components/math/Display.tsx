// Mathematical display components shared by every explanation.
import { Info, Lightbulb, Shuffle, TriangleAlert } from "lucide-react";
import { useState, type KeyboardEvent, type ReactNode } from "react";
import { t } from "../../i18n";
import { cx } from "../cx";
import { useScrollFocus } from "../scrollFocus";
import { InlineMath, plainMath, tex, type ValueClick } from "./tex";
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
  /** A colour name for each column (`data-tone`), e.g. the colour of the basis vector it is the image of. */
  colTones?: readonly string[] | undefined;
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
    // A radical sign and a named operator take room of their own.
    .replace(/\\sqrt/g, "√√")
    // Commands that only arrange what they hold take no room; any other one (a Greek letter, an operator) is one sign.
    .replace(/\\(left|right|big|Big|displaystyle|textstyle|mathrm|mathbf|mathit|text|operatorname|quad|qquad)(?![a-zA-Z])/g, "")
    .replace(/\\[a-zA-Z]+/g, "x")
    .replace(/\\.|[{}_^\s]/g, "").length;
}

export function MatrixDisplay({ rows, augmented = 0, highlight, rowNotes, colHeads, colTones, onCellClick, size = "m", delimiter = "paren" }: MatrixDisplayProps) {
  const cols = rows[0]?.length ?? 0;
  const split = augmented > 0 ? cols - augmented : -1;
  // Each column is as wide as its own longest entry needs, and never narrower than a cell.
  const columns = Array.from({ length: cols }, (_, c) => `max(var(--m-cell), calc(${Math.max(1, ...rows.map((row) => visualLength(row[c] ?? "")))} * 1.25ch + var(--space-3)))`).join(" ");
  // Cells that open the inspector are a grid: one Tab stop, the arrows move from cell to cell.
  const [active, setActive] = useState<[number, number]>([0, 0]);
  const [atRow, atCol] = [Math.min(active[0], rows.length - 1), Math.min(active[1], cols - 1)];
  const keys = (event: KeyboardEvent<HTMLElement>, r: number, c: number) => {
    if (!onCellClick || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onCellClick(r, c);
      return;
    }
    const next: [number, number] | undefined =
      event.key === "ArrowUp" ? [r - 1, c]
      : event.key === "ArrowDown" ? [r + 1, c]
      : event.key === "ArrowLeft" ? [r, c - 1]
      : event.key === "ArrowRight" ? [r, c + 1]
      : event.key === "Home" ? [r, 0]
      : event.key === "End" ? [r, cols - 1]
      : undefined;
    if (!next) return;
    event.preventDefault();
    event.currentTarget.closest("[role=grid]")?.querySelector<HTMLElement>(`[data-at="${next[0]},${next[1]}"]`)?.focus();
  };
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
        <div className={cx(styles.matrix, delimiter === "bars" && styles.bars)} style={{ "--cols": cols } as React.CSSProperties} role={onCellClick ? "grid" : "table"} aria-label={onCellClick ? t("ui.value.grid", { rows: rows.length, cols }) : undefined}>
          {rows.map((row, r) => (
            <div key={r} role="row" className={styles.matrixRow}>
              {row.map((cell, c) => {
                const role = roleOf(highlight, r, c);
                return (
                  <span
                    key={c}
                    role={onCellClick ? "gridcell" : "cell"}
                    tabIndex={onCellClick ? (r === atRow && c === atCol ? 0 : -1) : undefined}
                    aria-label={onCellClick ? plainMath(cell) : undefined}
                    data-at={onCellClick ? `${r},${c}` : undefined}
                    onFocus={onCellClick ? () => setActive([r, c]) : undefined}
                    onKeyDown={onCellClick ? (event) => keys(event, r, c) : undefined}
                    className={cx(styles.cell, c === split && styles.afterBar, onCellClick && styles.clickable)}
                    data-role={role}
                    data-tone={colTones?.[c]}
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
  /** Heading of the sign row and of the function row; `variable` heads the abscissas. */
  variable: string;
  signLabel: string;
  funcLabel: string;
  /** Remarkable abscissas, left to right, including the bounds. */
  points: { x: string; mark: "plain" | "zero" | "forbidden" | "bound"; value?: string; left?: string; right?: string }[];
  /** One entry per stretch between consecutive points; `sign` null is outside the domain. */
  intervals: { sign: "+" | "-" | "0" | null; shape: "up" | "down" | "flat" | "convex" | "concave" | "none" }[];
  onValueClick?: ValueClick;
}

/** The two ends of each arrow, and the bend of each convexity mark, in a 80 × 48 box. */
const ARROWS = {
  up: ["M6 42 L74 6", "66,6 74,6 71,13.5"],
  down: ["M6 6 L74 42", "66,42 74,42 71,34.5"],
  flat: ["M6 24 L74 24", "67,19 74,24 67,29"],
  convex: ["M8 8 Q40 70 72 8", ""],
  concave: ["M8 40 Q40 -22 72 40", ""],
} as const;

/** Tableau de variations: x, sign of the derivative, what the function does. */
export function VariationTable({ variable, signLabel, funcLabel, points, intervals, onValueClick }: VariationTableProps) {
  const columns = points.length * 2 - 1;
  // A forbidden value needs room for a limit on each side of its double bar.
  const widths = Array.from({ length: columns }, (_, i) => (i % 2 === 1 ? "var(--v-stretch)" : points[i / 2]?.mark === "forbidden" ? "var(--v-forbidden)" : "var(--v-point)"));
  const template = `var(--v-label) ${widths.join(" ")}`;
  const at = (i: number) => (i % 2 === 0 ? points[i / 2] : undefined);
  const between = (i: number) => (i % 2 === 1 ? intervals[(i - 1) / 2] : undefined);
  const indexes = Array.from({ length: columns }, (_, i) => i);
  const math = (latex: string) => <InlineMath latex={`\\displaystyle ${latex}`} onValueClick={onValueClick} />;
  const forbidden = (i: number) => at(i)?.mark === "forbidden" && styles.forbidden;
  const scroll = useScrollFocus<HTMLDivElement>(t("ui.scroll.table"));
  // Where a value sits in the function row: high after a rise or before a fall.
  const level = (i: number, side: "left" | "right") => {
    const shape = intervals[side === "left" ? i / 2 - 1 : i / 2]?.shape;
    return (side === "left" ? shape === "up" : shape === "down") ? styles.vHigh : shape === "up" || shape === "down" ? styles.vLow : undefined;
  };
  return (
    <div ref={scroll} className={styles.variationScroll} data-testid="variation-table">
      <div className={styles.variation} style={{ "--template": template } as React.CSSProperties} role="table">
        <div className={styles.vRow} role="row">
          <span className={styles.vLabel} role="rowheader"><NamedMath name={plainMath(variable)}><InlineMath latex={variable} /></NamedMath></span>
          {indexes.map((i) => (
            <span key={i} className={styles.vCell} role="cell">{at(i) && math(at(i)!.x)}</span>
          ))}
        </div>
        <div className={styles.vRow} role="row">
          <span className={styles.vLabel} role="rowheader"><NamedMath name={plainMath(signLabel)}><InlineMath latex={signLabel} /></NamedMath></span>
          {indexes.map((i) => {
            const interval = between(i);
            return (
              <span key={i} className={cx(styles.vCell, forbidden(i), interval?.sign === null && styles.vOutside)} role="cell">
                {interval?.sign ? <InlineMath latex={interval.sign} /> : at(i)?.mark === "zero" ? <InlineMath latex="0" /> : null}
              </span>
            );
          })}
        </div>
        <div className={cx(styles.vRow, styles.vTall)} role="row">
          <span className={styles.vLabel} role="rowheader"><NamedMath name={plainMath(funcLabel)}><InlineMath latex={funcLabel} /></NamedMath></span>
          {indexes.map((i) => {
            const point = at(i);
            const interval = between(i);
            if (interval) {
              const arrow = interval.shape === "none" ? undefined : ARROWS[interval.shape];
              return (
                <span key={i} className={cx(styles.vCell, styles.vArrow, !arrow && styles.vOutside)} role="cell" data-shape={interval.shape}>
                  {arrow && (
                    <svg viewBox="0 0 80 48" aria-hidden>
                      <path d={arrow[0]} />
                      {arrow[1] && <polyline points={arrow[1]} />}
                    </svg>
                  )}
                </span>
              );
            }
            if (point?.mark === "forbidden") {
              return (
                <span key={i} className={cx(styles.vCell, styles.vSides, styles.forbidden)} role="cell">
                  <span className={cx(styles.vSide, level(i, "left"))}>{point.left && math(point.left)}</span>
                  <span className={cx(styles.vSide, level(i, "right"))}>{point.right && math(point.right)}</span>
                </span>
              );
            }
            // At an end only one side exists; inside, the two sides agree on a turning point.
            const height = i === 0 ? level(i, "right") : i === columns - 1 ? level(i, "left") : level(i, "left");
            return (
              <span key={i} className={cx(styles.vCell, height)} role="cell">
                {point?.value && math(point.value)}
              </span>
            );
          })}
        </div>
      </div>
    </div>
  );
}

/**
 * A heading that is mathematics alone, with its name in plain text beside it: not every tool reads
 * typeset mathematics. The typesetting is silenced only when it holds nothing to press.
 */
export function NamedMath({ name, pressable = false, children }: { name: string | undefined; pressable?: boolean; children: ReactNode }) {
  if (!name) return <>{children}</>;
  return (
    <>
      <span aria-hidden={pressable ? undefined : true}>{children}</span>
      <span className="sr-only">{name}</span>
    </>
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
  /** The name of each heading written as a ready node that holds only mathematics. */
  columnNames?: (string | undefined)[] | undefined;
  /** Numbers are aligned to the right (default); a table of notation and words reads better from the left. */
  align?: "end" | "start";
}

export function DataTableDisplay({ columns, columnNames, rows, footer, highlight, align = "end" }: DataTableDisplayProps) {
  const role = (r: number, c: number) => highlight?.find((h) => h.row === r && (h.col === undefined || h.col === c))?.role;
  const scroll = useScrollFocus<HTMLDivElement>(t("ui.scroll.table"));
  return (
    <div ref={scroll} className={styles.tableScroll}>
    <table className={styles.table} data-align={align}>
      <thead>
        <tr>{columns.map((column, c) => (column === "" ? <td key={c} /> : typeof column === "string" ? <th key={c}><NamedMath name={plainMath(column)}><span dangerouslySetInnerHTML={{ __html: tex(column) }} /></NamedMath></th> : <th key={c}><NamedMath name={columnNames?.[c]}>{column}</NamedMath></th>))}</tr>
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
    </div>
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

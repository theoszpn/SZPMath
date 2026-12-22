// Engine protocol, version 1. This file is the single definition of what crosses
// the worker boundary. The Python side mirrors it (core/szpmath_core/api.py) and the
// trace shape is checked against core/szpmath_core/trace/schema.json in the core tests.

export const PROTOCOL_VERSION = 1;

/** A parameter of a sentence: notation, a clickable value, or a plain word or number. */
export type Param = { latex: string } | { value: string } | { plain: string };

/** A sentence: an i18n key and its parameters. The locale decides the words and their order. */
export interface TextRef {
  key: string;
  params: Record<string, Param>;
}

export type HighlightRole = "pivot" | "target" | "changed" | "result" | "rejected";

export interface Highlight {
  cells?: { row: number; col: number; role: HighlightRole }[];
  rows?: { row: number; role: HighlightRole }[];
  cols?: { col: number; role: HighlightRole }[];
}

/** A linear system at one moment, in both writings: augmented matrix and brace. */
export interface SystemBlock {
  type: "system";
  matrix: {
    rows: string[][];
    augmented: number;
    colHeads: string[];
    highlight?: Highlight;
    rowNotes: (string | null)[];
    /** The value behind each entry, so that an entry can be inspected. */
    cellValues: (string | null)[][];
  };
  brace: { rows: string[][]; labels: (string | null)[] };
}

/** One matrix inside a `matrices` block. */
export interface MatrixItem {
  kind: "matrix";
  rows: string[][];
  /** Parentheses for a matrix, vertical bars for a determinant. */
  delimiter: "paren" | "bars";
  augmented?: number;
  highlight?: Highlight;
  /** The value behind each entry, so that an entry can be inspected. */
  cellValues?: (string | null)[][];
}
/** A line of matrices and notation, such as `A × B = C` or `det(A) = |…| = 5`. */
export interface MatricesBlock {
  type: "matrices";
  items: (MatrixItem | { kind: "latex"; latex: string })[];
}

/** A cell of a `table` block: notation (values inside are clickable), or words from the locale. */
export type TableCell = { latex: string } | { text: TextRef };

/** A table with a heading row; `highlight` marks whole rows. */
export interface TableBlock {
  type: "table";
  head: TableCell[];
  rows: TableCell[][];
  highlight?: { row: number; role: HighlightRole }[];
}

/** Values of a function on a grid of the window, row by row from the bottom; null where it is not defined. */
export interface PlotGrid {
  nx: number;
  ny: number;
  values: (number | null)[];
}

/** A tableau de variations, or of convexity: `intervals[i]` lies between `points[i]` and `points[i + 1]`. */
export interface VariationTableBlock {
  type: "variation-table";
  variable: string;
  signLabel: string;
  funcLabel: string;
  /** Values are LaTeX, with clickable values inside; `left` and `right` are the limits around a forbidden value. */
  points: { x: string; mark: "plain" | "zero" | "forbidden" | "bound"; value?: string; left?: string; right?: string }[];
  /** `sign` is null outside the domain. */
  intervals: { sign: "+" | "-" | "0" | null; shape: "up" | "down" | "flat" | "convex" | "concave" | "none" }[];
}

/** A drawing of the plane. Positions are screen geometry, never results. */
export interface PlotBlock {
  type: "plot";
  titleKey: string;
  /** `false` for a drawing that only belongs to its step: it is never pinned beside the explanation. */
  pin?: boolean;
  window: { x: [number, number]; y: [number, number] };
  xLabel: string;
  yLabel: string;
  /** The shaded polygon, already limited to the window. */
  region?: [number, number][];
  /** What the shaded polygon is, for the legend (a key of the locale). */
  regionKey?: string;
  /** The line `a x + b y = c`; `label` is drawn next to it, `latex` is its entry in the legend. */
  lines: { a: number; b: number; c: number; role: "constraint" | "level" | "tangent" | "asymptote"; label?: string; latex?: string }[];
  /** Graphs of functions, limited to the window; branches are never joined. */
  curves?: { branches: [number, number][][]; role: "main" | "secondary" | "third" | "fourth"; latex?: string }[];
  contours: { grid: PlotGrid; levels: number[]; role: "constraint" | "level" }[];
  arrows: { from: [number, number]; to: [number, number]; role: "gradient" | "path" }[];
  /** `value` is the id of the value the inspector opens when the point is clicked. */
  points: { x: number; y: number; role: "vertex" | "optimum" | "point"; label?: string; value?: string }[];
}

/** A statistical drawing. Positions are screen geometry, never results; names of slices and bars are the student's words. */
export interface ChartBlock {
  type: "chart";
  kind: "bars" | "histogram" | "pie" | "cumulative" | "box" | "scatter";
  titleKey: string;
  xKey?: string;
  yKey?: string;
  data?: [number, number][];
  labels?: string[];
  /** Abscissas of the bars of an event (bars): the other bars are dimmed. */
  marked?: number[];
  /** A second series beside the bars, one height per bar, and the locale keys naming the two series (bars). */
  compare?: number[];
  seriesKeys?: string[];
  classes?: [number, number, number][];
  values?: number[];
  step?: boolean;
  level?: number;
  mark?: number;
  box?: { min: number; q1: number; median: number; q3: number; max: number; outliers: number[] };
  line?: { a: number; b: number };
  curve?: [number, number][];
}

/** A drawn tree (a decision tree): boxes joined by branches, from the root down. */
export interface TreeBlock {
  type: "tree";
  titleKey: string;
  /** A parent is listed before its children; children are drawn from left to right in the order of the list. */
  nodes: {
    id: string;
    /** `null` for the root. */
    parent: string | null;
    /** LaTeX of the name of the node. */
    name: string;
    /** What is written on the branch that leads to this node. */
    branch?: TableCell;
    /** The lines of the box: notation (values inside are clickable) or words of the locale. */
    lines: TableCell[];
    leaf: boolean;
    /** On the path that is being followed (a prediction). */
    marked?: boolean;
  }[];
}

export type Block =
  | ChartBlock
  | TreeBlock
  | { type: "paragraph"; text: TextRef }
  | { type: "math"; latex: string; valueRefs: string[] }
  | { type: "callout"; tone: "remark" | "alternative" | "warning" | "tip" | "hors-programme"; text: TextRef }
  | { type: "result"; tone: "result" | "rejected"; text: TextRef }
  | { type: "rule"; nameKey: string; latex: string }
  | MatricesBlock
  | SystemBlock
  | TableBlock
  | PlotBlock
  | VariationTableBlock;

export interface Value {
  id: string;
  latex: string;
  exact: string;
  approx?: string;
  /** LaTeX of the computation that produced this value. */
  derivation?: string;
  role: string;
  producedBy: string | null;
  concepts: string[];
}

export interface Step {
  id: string;
  kind: string;
  phase: string | null;
  parentId: string | null;
  children: string[];
  title?: TextRef;
  blocks: Block[];
  values: string[];
  concepts: string[];
  /** A titled child step is shown inside its parent; `collapsed` folds it until the reader opens it. */
  collapsed?: boolean;
  /** A titled child written in its place: the number of blocks of its parent shown before it. Without it, it comes after them all. */
  after?: number;
  data?: Record<string, unknown>;
}

export interface QuestionOption {
  id: string;
  latex?: string;
  key?: string;
}

export interface Question {
  id: string;
  kind: string;
  stepId: string | null;
  answerType: "matrix" | "row-operation" | "expression" | "expressions" | "number" | "choice" | "choices" | "cell";
  prompt: TextRef;
  options?: QuestionOption[];
  /** Size of a matrix answer. */
  shape?: { rows: number; cols: number; augmented?: number };
  decomposes: boolean;
}

export interface Trace {
  page: string;
  input: Record<string, unknown>;
  phases: { id: string; titleKey: string }[];
  intro: Block[];
  steps: Step[];
  values: Record<string, Value>;
  conclusion: Block[];
  summary: Record<string, unknown>;
  questions: Question[];
  concepts: string[];
}

/** The marking of an answer in practice mode (SPEC §8.3). */
export interface Verdict {
  verdict: "correct" | "valid-alternative" | "incorrect";
  noteKey?: string;
  params?: Record<string, string>;
  [extra: string]: unknown;
}

export interface EngineVersions {
  protocol: number;
  core: string;
  sympy: string;
  mpmath: string;
  pyodide: string;
}

export interface EngineTimings {
  /** Milliseconds from worker start to the engine being ready to solve. */
  readyMs: number;
  runtimeMs: number;
  packagesMs: number;
  importMs: number;
}

export type EngineRequest =
  | { type: "init"; baseUrl: string }
  | { type: "solve"; id: number; page: string; input: unknown; options: SolveOptions }
  | { type: "preview"; id: number; kind: PreviewKind; text: string; variables?: string[]; options: SolveOptions }
  | { type: "check"; id: number; page: string; kind: string; answer: unknown; context: unknown }
  | { type: "generate"; id: number; page: string; level: number; seed: number };

/** What a field holds: an exact number, a matrix entry (number or parameter), an expression, an equation between two expressions, a constraint (`≤`, `≥` or `=`). */
export type PreviewKind = "number" | "entry" | "expression" | "equation" | "relation";

export type Preview =
  | { ok: true; latex: string }
  | { ok: false; messageKey: string; params: Record<string, string> };

export interface SolveOptions {
  locale: string;
  rounding: number;
  /** Decimals of intermediate values and probabilities (SPEC §11.7). */
  precision?: number;
}

export type EngineError =
  | { type: "error"; id: number; kind: "invalid-input"; messageKey: string; field: string | null; params: Record<string, string> }
  | { type: "error"; id: number; kind: "invalid-request"; messageKey: string; params: Record<string, string> }
  | { type: "error"; id: number; kind: "internal"; messageKey: string; params: Record<string, string> };

export type EngineResponse =
  | { type: "ready"; versions: EngineVersions; timings: EngineTimings }
  | { type: "failed"; detail: string }
  | { type: "result"; id: number; payload: unknown }
  | EngineError;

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

export type Block =
  | { type: "paragraph"; text: TextRef }
  | { type: "math"; latex: string; valueRefs: string[] }
  | { type: "callout"; tone: "remark" | "alternative" | "warning" | "tip" | "hors-programme"; text: TextRef }
  | { type: "result"; tone: "result" | "rejected"; text: TextRef }
  | { type: "rule"; nameKey: string; latex: string }
  | MatricesBlock
  | SystemBlock;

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

/** What a field holds: an exact number, a matrix entry (number or parameter), an expression, an equation between two expressions. */
export type PreviewKind = "number" | "entry" | "expression" | "equation";

export type Preview =
  | { ok: true; latex: string }
  | { ok: false; messageKey: string; params: Record<string, string> };

export interface SolveOptions {
  locale: string;
  rounding: number;
}

export type EngineError =
  | { type: "error"; id: number; kind: "invalid-input"; messageKey: string; field: string | null; params: Record<string, string> }
  | { type: "error"; id: number; kind: "internal"; messageKey: string; params: Record<string, string> };

export type EngineResponse =
  | { type: "ready"; versions: EngineVersions; timings: EngineTimings }
  | { type: "failed"; detail: string }
  | { type: "result"; id: number; payload: unknown }
  | EngineError;

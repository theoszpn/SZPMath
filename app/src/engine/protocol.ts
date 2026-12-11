// Engine protocol, version 1. This file is the single definition of what crosses
// the worker boundary. The Python side mirrors it (core/szpmath_core/api.py) and the
// trace shape is checked against core/szpmath_core/trace/schema.json in the core tests.

export const PROTOCOL_VERSION = 1;

export type Token =
  | { type: "text"; key: string; params?: Record<string, string | number> }
  | { type: "value"; valueId: string }
  | { type: "concept"; conceptId: string }
  | { type: "math"; latex: string };

export type Block =
  | { type: "paragraph"; tokens: Token[] }
  | { type: "math"; latex: string; valueRefs: string[] }
  | { type: "matrix"; ref: { rows: string[][] }; augmented?: boolean }
  | { type: "result"; tokens: Token[] };

export interface Value {
  id: string;
  latex: string;
  exact: string;
  approx?: string;
  role: string;
  producedBy: string | null;
  concepts: string[];
}

export interface Step {
  id: string;
  kind: string;
  parentId: string | null;
  children: string[];
  blocks: Block[];
  values: string[];
  concepts: string[];
}

export interface Trace {
  page: string;
  input: Record<string, unknown>;
  blocks: Block[];
  steps: Step[];
  values: Record<string, Value>;
  conclusion: Block;
  questions: unknown[];
  figures: Record<string, unknown>;
  concepts: string[];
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
  | { type: "preview"; id: number; kind: PreviewKind; text: string; variables?: string[]; options: SolveOptions };

/** What a field holds: an exact number, a matrix entry (number or parameter), an expression. */
export type PreviewKind = "number" | "entry" | "expression";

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

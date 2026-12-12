// Runs a page's solver through the engine and tracks the result.
import { useCallback, useEffect, useState } from "react";
import { engine, EngineRequestError, type EngineState } from "../engine/client";
import type { Trace } from "../engine/protocol";
import { useStore } from "../state/store";

export type SolveState =
  | { status: "idle" }
  | { status: "running" }
  | { status: "done"; trace: Trace }
  | { status: "invalid"; messageKey: string; field: string | null; params: Record<string, string> }
  | { status: "failed" };

export function useEngineStatus(): EngineState["status"] {
  const [status, setStatus] = useState(engine.getState().status);
  useEffect(() => engine.subscribe((state) => setStatus(state.status)), []);
  return status;
}

export function useSolve(page: string) {
  const [state, setState] = useState<SolveState>({ status: "idle" });
  const rounding = useStore((s) => s.rounding.general);
  // Intermediate values and probabilities keep more decimals than final results (SPEC §11.7).
  const precision = useStore((s) => s.rounding.probability);
  const solve = useCallback(
    async (input: unknown) => {
      setState({ status: "running" });
      try {
        setState({ status: "done", trace: await engine.solve(page, input, { locale: "fr", rounding, precision }) });
      } catch (error) {
        if (error instanceof EngineRequestError && error.error.kind === "invalid-input") {
          setState({ status: "invalid", messageKey: error.error.messageKey, field: error.error.field, params: error.error.params });
        } else setState({ status: "failed" });
      }
    },
    [page, rounding, precision],
  );
  const reset = useCallback(() => setState({ status: "idle" }), []);
  return { state, solve, reset };
}

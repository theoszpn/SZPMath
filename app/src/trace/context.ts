// What a rendered trace needs from its surroundings: the trace itself, how systems are
// written, and what happens when a value or a key word is clicked.
import { createContext, useContext } from "react";
import type { Trace } from "../engine/protocol";
import type { SystemDisplay } from "../state/store";

export interface TraceContextValue {
  trace?: Trace;
  display: SystemDisplay;
  /** Smaller matrices, for the inspector. */
  compact?: boolean;
  /** A colour name per column for the square matrices of that order written in parentheses (the `transformations` page). */
  columnTones?: readonly string[];
  onValue?: (valueId: string) => void;
  onConcept?: (conceptId: string) => void;
  /** Inside another control (the title of a folded step): values and words answer the mouse; their buttons stand outside. */
  mouseOnly?: boolean;
}

export const TraceContext = createContext<TraceContextValue>({ display: "matrix" });
export const useTrace = () => useContext(TraceContext);

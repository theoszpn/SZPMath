// The inspector's content and navigation (SPEC §8.2). Clicking a value shows where it comes
// from; clicking a key word shows its glossary entry. Content inside is itself clickable:
// each click pushes a view, and the back button pops it.
import { useCallback, useMemo, useState, type ReactNode } from "react";
import { Inspector } from "../components/Inspector";
import { ConceptLink, InlineMath, MathBlock } from "../components/math/tex";
import { concept } from "../content/glossary";
import type { Trace } from "../engine/protocol";
import { hasKey, t } from "../i18n";
import { useStore } from "../state/store";
import { TraceContext, type TraceContextValue } from "./context";
import { StepBody } from "./Explanation";
import { ContentText, RichText } from "./RichText";
import styles from "./Trace.module.css";

export type InspectorView = { type: "value"; id: string } | { type: "concept"; id: string };

export function ConceptView({ id, onConcept }: { id: string; onConcept: (id: string) => void }) {
  const entry = concept(id);
  if (!entry) return null;
  return (
    <div className={styles.inspect} data-testid="concept-view">
      <div className={styles.inspectShort}>
        <ContentText source={entry.short} />
      </div>
      <ContentText source={entry.detail} />
      <span className={styles.inspectLabel}>{t("inspector.concept.example")}</span>
      <div className={styles.inspectExample}>
        <ContentText source={entry.example} />
      </div>
      {entry.related.length > 0 && (
        <>
          <span className={styles.inspectLabel}>{t("inspector.concept.related")}</span>
          <div className={styles.inspectLinks}>
            {entry.related.map((related) => (
              <ConceptLink key={related} conceptId={related} onClick={onConcept}>
                {concept(related)?.term ?? related}
              </ConceptLink>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function ValueView({ trace, id }: { trace: Trace; id: string }) {
  const value = trace.values[id];
  if (!value) return null;
  const step = value.producedBy ? trace.steps.find((s) => s.id === value.producedBy) : undefined;
  const role = `role.${value.role}`;
  return (
    <div className={styles.inspect} data-testid="value-view">
      <span className={styles.inspectValue}>
        <InlineMath latex={value.latex} />
      </span>
      {hasKey(role) && <p>{t(role)}</p>}
      {!step && <p>{t("inspector.value.input")}</p>}
      {value.derivation && (
        <>
          <span className={styles.inspectLabel}>{t("inspector.value.computation")}</span>
          <MathBlock latex={value.derivation} align="start" />
        </>
      )}
      {step && (
        <>
          <span className={styles.inspectLabel}>{t("inspector.value.step")}</span>
          <div className={styles.inspectStep}>
            {step.title && (
              <p className={styles.inspectShort}>
                <RichText text={step.title} />
              </p>
            )}
            <StepBody step={step} />
          </div>
        </>
      )}
    </div>
  );
}

/** Holds the inspector's stack of views. Returns the handlers to open it and the element to render. */
export function useInspector(trace: Trace | undefined): { context: Pick<TraceContextValue, "onValue" | "onConcept">; element: ReactNode; close: () => void } {
  const [stack, setStack] = useState<InspectorView[]>([]);
  const rect = useStore((s) => s.inspector);
  const set = useStore((s) => s.set);
  const display = useStore((s) => s.systemDisplay);
  const push = useCallback(
    (view: InspectorView) => {
      set({ inspectTipSeen: true });
      setStack((current) => (JSON.stringify(current[current.length - 1]) === JSON.stringify(view) ? current : [...current, view]));
    },
    [set],
  );
  const close = useCallback(() => setStack([]), []);
  const context = useMemo(() => ({ onValue: (id: string) => push({ type: "value", id }), onConcept: (id: string) => push({ type: "concept", id }) }), [push]);
  const view = stack[stack.length - 1];

  let title: ReactNode = null;
  if (view?.type === "concept") title = concept(view.id)?.term;
  if (view?.type === "value") title = t("inspector.value.title");

  const element = (
    <Inspector
      open={view !== undefined}
      onClose={close}
      onBack={stack.length > 1 ? () => setStack((current) => current.slice(0, -1)) : undefined}
      title={title}
      rect={rect}
      onRectChange={(next) => set({ inspector: next })}
      viewKey={view ? `${view.type}:${view.id}` : undefined}
    >
      <TraceContext.Provider value={{ trace, display, compact: true, ...context }}>
        {view?.type === "concept" && <ConceptView id={view.id} onConcept={context.onConcept} />}
        {view?.type === "value" && trace && <ValueView trace={trace} id={view.id} />}
      </TraceContext.Provider>
    </Inspector>
  );
  return { context, element, close };
}

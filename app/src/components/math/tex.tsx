// KaTeX rendering. Values inside a formula are wrapped by the core in \htmlData{v=<id>}{…};
// that is the only trusted command, and it is what makes a value clickable.
import katex from "katex";
import "katex/dist/katex.min.css";
import type { MouseEvent } from "react";
import { cx } from "../cx";
import styles from "./Math.module.css";

const cache = new Map<string, string>();

export function tex(latex: string, display = false): string {
  const key = (display ? "D" : "I") + latex;
  let html = cache.get(key);
  if (html === undefined) {
    html = katex.renderToString(latex, {
      displayMode: display,
      throwOnError: false,
      strict: false,
      trust: (context) => context.command === "\\htmlData",
    });
    if (cache.size > 4000) cache.clear();
    cache.set(key, html);
  }
  return html;
}

export type ValueClick = (valueId: string, element: HTMLElement) => void;

function valueHandler(onValueClick?: ValueClick) {
  if (!onValueClick) return undefined;
  return (event: MouseEvent<HTMLElement>) => {
    const target = (event.target as HTMLElement).closest<HTMLElement>("[data-v]");
    if (target?.dataset["v"]) onValueClick(target.dataset["v"], target);
  };
}

export function InlineMath(props: { latex: string; onValueClick?: ValueClick; className?: string }) {
  return (
    <span
      className={cx(styles.inline, props.onValueClick && styles.interactive, props.className)}
      onClick={valueHandler(props.onValueClick)}
      dangerouslySetInnerHTML={{ __html: tex(props.latex) }}
    />
  );
}

export function MathBlock(props: { latex: string; onValueClick?: ValueClick; align?: "center" | "start" }) {
  return (
    <div
      className={cx(styles.block, props.align === "start" && styles.start, props.onValueClick && styles.interactive)}
      onClick={valueHandler(props.onValueClick)}
      dangerouslySetInnerHTML={{ __html: tex(props.latex, true) }}
    />
  );
}

/** A clickable value token inside running text. */
export function ValueChip(props: { latex: string; valueId: string; onClick?: ValueClick }) {
  return (
    <button
      type="button"
      className={styles.chip}
      data-v={props.valueId}
      onClick={(event) => props.onClick?.(props.valueId, event.currentTarget)}
      dangerouslySetInnerHTML={{ __html: tex(props.latex) }}
    />
  );
}

/** A clickable key word: opens its glossary entry. */
export function ConceptLink(props: { conceptId: string; children: React.ReactNode; onClick?: (conceptId: string, element: HTMLElement) => void }) {
  return (
    <button type="button" className={styles.concept} data-concept={props.conceptId} onClick={(event) => props.onClick?.(props.conceptId, event.currentTarget)}>
      {props.children}
    </button>
  );
}

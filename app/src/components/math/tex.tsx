// KaTeX rendering. Values inside a formula are wrapped by the core in \htmlData{v=<id>}{…};
// that is the only trusted command, and it is what makes a value clickable.
import katex from "katex";
import "katex/dist/katex.min.css";
import { useLayoutEffect, useRef, useState, type MouseEvent } from "react";
import { cx } from "../cx";
import styles from "./Math.module.css";

const cache = new Map<string, string>();

const ROWS = /\\begin\{(pmatrix|vmatrix|bmatrix|matrix|cases)\}((?:(?!\\begin\{)[\s\S])*?)\\end\{\1\}/g;

/**
 * Rows of a matrix, a column vector or a system that hold a fraction get more room: at KaTeX's
 * default spacing the fractions of neighbouring rows touch, and their value highlights overlap.
 */
export function roomyRows(latex: string): string {
  if (!latex.includes("\\frac") || !latex.includes("\\begin{")) return latex;
  return latex.replace(ROWS, (whole: string, env: string, body: string) => (body.includes("\\frac") ? `\\begin{${env}}${body.replace(/\\\\(?!\[)/g, "\\\\[0.5em]")}\\end{${env}}` : whole));
}

export function tex(latex: string, display = false): string {
  const key = (display ? "D" : "I") + latex;
  let html = cache.get(key);
  if (html === undefined) {
    html = katex.renderToString(roomyRows(latex), {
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

/**
 * A displayed formula. It is set in display mode; when it is wider than its container it is set again
 * in text mode, which KaTeX can break after `=`, `+` and `−`, so a long expansion wraps on several lines.
 * What cannot be broken (one wide matrix) still scrolls inside the block.
 */
export function MathBlock(props: { latex: string; onValueClick?: ValueClick; align?: "center" | "start" }) {
  const ref = useRef<HTMLDivElement>(null);
  const [wrapped, setWrapped] = useState(false);
  const width = useRef(0);

  useLayoutEffect(() => {
    const element = ref.current;
    if (!element) return;
    setWrapped(false);
    width.current = element.clientWidth;
    const observer = new ResizeObserver(() => {
      if (element.clientWidth !== width.current) {
        width.current = element.clientWidth;
        setWrapped(false);
      }
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, [props.latex]);

  useLayoutEffect(() => {
    const element = ref.current;
    if (element && !wrapped && element.scrollWidth > element.clientWidth + 1) setWrapped(true);
  });

  return (
    <div
      ref={ref}
      className={cx(styles.block, wrapped && styles.wrapped, props.align === "start" && styles.start, props.onValueClick && styles.interactive)}
      onClick={valueHandler(props.onValueClick)}
      dangerouslySetInnerHTML={{ __html: tex(props.latex, !wrapped) }}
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
  // A real inline element (not a <button>, which is an atomic inline box): the punctuation after it cannot wrap alone.
  const open = (element: HTMLElement) => props.onClick?.(props.conceptId, element);
  return (
    <span
      role="button"
      tabIndex={0}
      className={styles.concept}
      data-concept={props.conceptId}
      onClick={(event) => open(event.currentTarget)}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          open(event.currentTarget);
        }
      }}
    >
      {props.children}
    </span>
  );
}

// KaTeX rendering. Values inside a formula are wrapped by the core in \htmlData{v=<id>}{…};
// that is the only trusted command, and it is what makes a value clickable.
import katex from "katex";
import "katex/dist/katex.min.css";
import { useLayoutEffect, useRef, useState, type MouseEvent, type RefObject } from "react";
import { t } from "../../i18n";
import { cx } from "../cx";
import styles from "./Math.module.css";
import { ValueKeys } from "./ValueKeys";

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

/** The clickable values written in a formula, in reading order: their id and what they hold. */
export function valuesIn(latex: string): { id: string; latex: string }[] {
  const found: { id: string; latex: string }[] = [];
  for (const match of latex.matchAll(/\\htmlData\{v=([^{}]*)\}\{/g)) {
    const start = match.index + match[0].length;
    let end = start;
    for (let depth = 1; end < latex.length; end++) {
      if (latex[end] === "\\") end++;
      else if (latex[end] === "{") depth++;
      else if (latex[end] === "}" && --depth === 0) break;
    }
    found.push({ id: match[1]!, latex: latex.slice(start, end) });
  }
  return found;
}

/** The keyboard's buttons for the values of a formula set in `ref`. */
function FormulaKeys({ latex, formula }: { latex: string; formula: RefObject<HTMLElement | null> }) {
  const values = valuesIn(latex);
  // KaTeX does not keep the order of the source (a denominator comes first): the value is found by its id.
  const target = (index: number) => {
    const id = values[index]!.id;
    const nth = values.slice(0, index).filter((value) => value.id === id).length;
    return formula.current?.querySelectorAll<HTMLElement>(`[data-v="${CSS.escape(id)}"]`)[nth] ?? null;
  };
  return <ValueKeys label={t("ui.value.keys")} items={values.map((value) => plainMath(value.latex))} target={target} />;
}

export function InlineMath(props: { latex: string; onValueClick?: ValueClick; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  return (
    <>
      <span
        ref={ref}
        className={cx(styles.inline, props.onValueClick && styles.interactive, props.className)}
        onClick={valueHandler(props.onValueClick)}
        dangerouslySetInnerHTML={{ __html: tex(props.latex) }}
      />
      {props.onValueClick && <FormulaKeys latex={props.latex} formula={ref} />}
    </>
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
    <>
      <div
        ref={ref}
        className={cx(styles.block, wrapped && styles.wrapped, props.align === "start" && styles.start, props.onValueClick && styles.interactive)}
        onClick={valueHandler(props.onValueClick)}
        dangerouslySetInnerHTML={{ __html: tex(props.latex, !wrapped) }}
      />
      {props.onValueClick && <FormulaKeys latex={props.latex} formula={ref} />}
    </>
  );
}

const SIGNS: Record<string, string> = {
  pi: "π", infty: "∞", approx: "≈", cdot: "·", times: "×", pm: "±", le: "≤", leq: "≤", ge: "≥", geq: "≥", ne: "≠", neq: "≠", to: "→",
  alpha: "α", beta: "β", gamma: "γ", delta: "δ", lambda: "λ", mu: "μ", sigma: "σ", chi: "χ", theta: "θ", rho: "ρ", varepsilon: "ε", Delta: "Δ", Sigma: "Σ",
};

/** A value written on one line of text, for those who do not see it typeset (the name of its button). */
export function plainMath(latex: string): string {
  const wrap = (part: string) => (/^[-−]?[\p{L}\p{N},.]+$/u.test(part.trim()) ? part.trim() : `(${part.trim()})`);
  let text = latex
    .replace(/\{,\}/g, ",")
    // A matrix is read row by row.
    .replace(/\\begin\{array\}\{[^{}]*\}|\\(begin|end)\{\w+\}/g, " ")
    .replace(/\\\\(\[[^\]]*\])?/g, " ; ")
    .replace(/&/g, " ")
    .replace(/\\(left|right)\./g, "")
    .replace(/\\(left|right|displaystyle|textstyle|big|Big)(?![a-zA-Z])/g, "")
    .replace(/\\[,;:! ]|~/g, " ")
    .replace(/\\([%{}])/g, (_, sign: string) => (sign === "%" ? "%" : sign === "{" ? "⦃" : "⦄"));
  // Innermost groups first, until nothing changes.
  for (let previous = ""; previous !== text; ) {
    previous = text;
    text = text
      .replace(/\\htmlData\{[^{}]*\}\{([^{}]*)\}/g, "⟨$1⟩")
      .replace(/\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}/g, (_, top: string, bottom: string) => `${wrap(top)}/${wrap(bottom)}`)
      .replace(/\\sqrt\{([^{}]*)\}/g, (_, inner: string) => `√${wrap(inner)}`)
      .replace(/\\(?:mathrm|mathbf|mathit|mathbb|text|operatorname)\{([^{}]*)\}/g, "$1")
      .replace(/([\^_])\{([^{}]*)\}/g, (_, mark: string, inner: string) => `${mark}${wrap(inner)}`);
    // A bare group is opened only once no command is waiting for it.
    if (previous === text) text = text.replace(/(?<![a-zA-Z}⟩])\{([^{}]*)\}/g, "$1");
  }
  return text
    .replace(/[⟨⟩]/g, "")
    .replace(/\\([a-zA-Z]+)/g, (_, name: string) => SIGNS[name] ?? name)
    .replace(/⦃/g, "{")
    .replace(/⦄/g, "}")
    .replace(/\s+/g, " ")
    .trim();
}

/** A clickable value token inside running text. */
export function ValueChip(props: { latex: string; valueId: string; onClick?: ValueClick; mouseOnly?: boolean }) {
  if (props.mouseOnly)
    return (
      <span
        className={styles.chip}
        data-v={props.valueId}
        onClick={(event) => {
          event.preventDefault();
          props.onClick?.(props.valueId, event.currentTarget);
        }}
        dangerouslySetInnerHTML={{ __html: tex(props.latex) }}
      />
    );
  return (
    <button
      type="button"
      className={styles.chip}
      data-v={props.valueId}
      // Where nothing opens (practice), the name does not promise it.
      aria-label={props.onClick ? t("ui.value.inspect", { value: plainMath(props.latex) }) : plainMath(props.latex)}
      onClick={(event) => props.onClick?.(props.valueId, event.currentTarget)}
      dangerouslySetInnerHTML={{ __html: tex(props.latex) }}
    />
  );
}

/** A clickable key word: opens its glossary entry. */
export function ConceptLink(props: { conceptId: string; children: React.ReactNode; onClick?: (conceptId: string, element: HTMLElement) => void; mouseOnly?: boolean }) {
  // A real inline element (not a <button>, which is an atomic inline box): the punctuation after it cannot wrap alone.
  const open = (element: HTMLElement) => props.onClick?.(props.conceptId, element);
  if (props.mouseOnly)
    return (
      <span
        className={styles.concept}
        data-concept={props.conceptId}
        onClick={(event) => {
          event.preventDefault();
          open(event.currentTarget);
        }}
      >
        {props.children}
      </span>
    );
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

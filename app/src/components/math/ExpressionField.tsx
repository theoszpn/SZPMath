// Expression field: plain text in, live rendered preview out, with a palette of accepted symbols.
import { Sigma } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { engine } from "../../engine/client";
import type { Preview, PreviewKind } from "../../engine/protocol";
import { t } from "../../i18n";
import { IconButton } from "../Button";
import { cx } from "../cx";
import { Popover } from "../Surface";
import { InlineMath, tex } from "./tex";
import styles from "./Inputs.module.css";

export interface PaletteSymbol {
  /** LaTeX shown on the key. */
  key: string;
  /** Plain text inserted in the field. `|` marks where the caret goes. */
  insert: string;
}

export const EXPRESSION_SYMBOLS: PaletteSymbol[] = [
  { key: "x^2", insert: "^2" },
  { key: "x^n", insert: "^(|)" },
  { key: "\\sqrt{x}", insert: "sqrt(|)" },
  { key: "\\frac{a}{b}", insert: "(|)/()" },
  { key: "\\pi", insert: "pi" },
  { key: "e", insert: "e" },
  { key: "e^x", insert: "exp(|)" },
  { key: "\\ln", insert: "ln(|)" },
  { key: "\\sin", insert: "sin(|)" },
  { key: "\\cos", insert: "cos(|)" },
  { key: "\\tan", insert: "tan(|)" },
  { key: "|x|", insert: "abs(|)" },
  { key: "\\infty", insert: "oo" },
  { key: "\\times", insert: "*" },
  { key: "(\\,)", insert: "(|)" },
];

/** Debounced preview of a field through the engine. Undefined while nothing is typed or the engine is loading. */
export function usePreview(kind: PreviewKind, text: string, variables?: string[]): Preview | undefined {
  const [preview, setPreview] = useState<Preview>();
  const [ready, setReady] = useState(engine.getState().status === "ready");
  const key = variables?.join(",");
  useEffect(() => engine.subscribe((state) => setReady(state.status === "ready")), []);
  useEffect(() => {
    if (!text.trim() || !ready) {
      setPreview(undefined);
      return;
    }
    let live = true;
    const timer = setTimeout(() => {
      engine.preview(kind, text, variables).then((result) => live && setPreview(result), () => undefined);
    }, 120);
    return () => {
      live = false;
      clearTimeout(timer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [kind, text, key, ready]);
  return preview;
}

export interface ExpressionFieldProps {
  value: string;
  onChange: (value: string) => void;
  /** LaTeX shown before the field, e.g. `f(x) =`. */
  prefix?: string;
  variables?: string[];
  placeholder?: string;
  symbols?: PaletteSymbol[];
  label: string;
  /** Extra buttons at the end of the field (history, copy, paste). */
  actions?: ReactNode;
  /** What is typed: an expression (default), an equation `left = right`, or a constraint `left <= right`. */
  kind?: "expression" | "equation" | "relation";
}

export function ExpressionField({ value, onChange, prefix, variables, placeholder, symbols = EXPRESSION_SYMBOLS, label, actions, kind = "expression" }: ExpressionFieldProps) {
  const input = useRef<HTMLInputElement>(null);
  const paletteButton = useRef<HTMLSpanElement>(null);
  const [open, setOpen] = useState(false);
  const preview = usePreview(kind, value, variables);

  const insert = (symbol: PaletteSymbol) => {
    const field = input.current;
    if (!field) return;
    const start = field.selectionStart ?? value.length;
    const end = field.selectionEnd ?? value.length;
    const caret = symbol.insert.indexOf("|");
    const text = symbol.insert.replace("|", "");
    onChange(value.slice(0, start) + text + value.slice(end));
    requestAnimationFrame(() => {
      field.focus();
      const position = start + (caret >= 0 ? caret : text.length);
      field.setSelectionRange(position, position);
    });
  };

  return (
    <div className={styles.expression}>
      <div className={cx(styles.expressionControl, preview && !preview.ok && styles.invalid)}>
        {prefix && <span className={styles.expressionPrefix} dangerouslySetInnerHTML={{ __html: tex(prefix) }} />}
        <input
          ref={input}
          className={styles.expressionInput}
          value={value}
          placeholder={placeholder}
          aria-label={label}
          aria-invalid={(preview && !preview.ok) || undefined}
          spellCheck={false}
          autoComplete="off"
          onChange={(event) => onChange(event.target.value)}
        />
        <span ref={paletteButton}>
          <IconButton size="s" label={t("ui.expression.symbols")} active={open} onClick={() => setOpen(!open)}>
            <Sigma />
          </IconButton>
        </span>
        {actions}
      </div>
      <div className={styles.preview} aria-live="polite">
        {preview?.ok && <InlineMath latex={`\\displaystyle ${preview.latex}`} />}
        {preview && !preview.ok && <span className={styles.previewError}>{t(preview.messageKey, preview.params)}</span>}
      </div>
      <Popover open={open} onClose={() => setOpen(false)} anchor={paletteButton.current} align="end" label={t("ui.expression.symbols")}>
        <div className={styles.palette}>
          {symbols.map((symbol) => (
            <button key={symbol.key} type="button" className={styles.paletteKey} title={symbol.insert.replace("|", "")} onClick={() => insert(symbol)} dangerouslySetInnerHTML={{ __html: tex(symbol.key) }} />
          ))}
        </div>
      </Popover>
    </div>
  );
}

/** Reads `L2 <- 2L2 - 3L1` or `L1 <-> L3` typed in any reasonable way. Null when it is not a row operation. */
export function rowOperationToLatex(text: string): string | null {
  const source = text.replace(/\s+/g, "").replace(/<->|<=>|↔/g, "↔").replace(/<-|<=|←|:=/g, "←").replace(/[−–]/g, "-");
  const swap = /^L(\d+)↔L(\d+)$/i.exec(source);
  if (swap) return `L_{${swap[1]}} \\leftrightarrow L_{${swap[2]}}`;
  const assign = /^L(\d+)←(.+)$/i.exec(source);
  if (!assign) return null;
  const terms = assign[2]!.match(/[+-]?(\(?-?\d+(?:[.,]\d+)?(?:\/\d+)?\)?)?\*?L\d+/gi);
  if (!terms || terms.join("") !== assign[2]) return null;
  const body = terms
    .map((term, i) => {
      const match = /^([+-]?)\(?(-?\d+(?:[.,]\d+)?(?:\/(\d+))?)?\)?\*?L(\d+)$/i.exec(term)!;
      const sign = match[1] === "-" ? "-" : i === 0 ? "" : "+";
      const coefficient = match[2]?.includes("/") ? `\\tfrac{${match[2].split("/")[0]}}{${match[3]}}` : (match[2] ?? "").replace(".", "{,}");
      return `${sign} ${coefficient === "1" ? "" : coefficient}L_{${match[4]}}`;
    })
    .join(" ");
  return `L_{${assign[1]}} \\leftarrow ${body.trim()}`;
}

/** Row-operation field (practice mode): accepts `L2 <- 2L2 - 3L1` and shows it as written on paper. */
export function RowOperationField(props: { value: string; onChange: (value: string) => void; label: string; placeholder?: string }) {
  const latex = props.value.trim() ? rowOperationToLatex(props.value) : undefined;
  return (
    <div className={styles.expression}>
      <div className={cx(styles.expressionControl, latex === null && styles.invalid)}>
        <input
          className={styles.expressionInput}
          value={props.value}
          placeholder={props.placeholder}
          aria-label={props.label}
          aria-invalid={latex === null || undefined}
          spellCheck={false}
          autoComplete="off"
          onChange={(event) => props.onChange(event.target.value)}
        />
      </div>
      <div className={styles.preview} aria-live="polite">
        {latex && <InlineMath latex={latex} />}
        {latex === null && <span className={styles.previewError}>{t("ui.rowOperation.invalid")}</span>}
      </div>
    </div>
  );
}

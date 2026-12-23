// Surfaces and overlays: Card, Tag, Popover, Dialog, SideSheet, Toast, SplitPane.
import { X } from "lucide-react";
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type HTMLAttributes, type PointerEvent as ReactPointerEvent, type ReactNode } from "react";
import { IconButton } from "./Button";
import { cx } from "./cx";
import { useDismiss } from "./overlay";
import styles from "./Surface.module.css";

export function Card({ className, padded = true, ...rest }: HTMLAttributes<HTMLDivElement> & { padded?: boolean }) {
  return <div className={cx(styles.card, padded && styles.padded, className)} {...rest} />;
}

/** Small label. `tone="note"` is used for "Hors programme" and "Bonus". */
export function Tag(props: { children: ReactNode; tone?: "neutral" | "accent" | "note" | "success" | "warning" | "danger" }) {
  return <span className={cx(styles.tag, styles[`tag-${props.tone ?? "neutral"}`])}>{props.children}</span>;
}

export interface PopoverProps {
  open: boolean;
  onClose: () => void;
  anchor: HTMLElement | null;
  children: ReactNode;
  align?: "start" | "end";
  label: string;
  className?: string;
}

/** A floating panel attached below its anchor. Closes on Escape and on outside click. */
export function Popover({ open, onClose, anchor, children, align = "start", label, className }: PopoverProps) {
  const ref = useRef<HTMLDivElement>(null);
  const [style, setStyle] = useState<CSSProperties>({});
  useDismiss(open, onClose, ref, anchor);
  useLayoutEffect(() => {
    if (!open || !anchor) return;
    const rect = anchor.getBoundingClientRect();
    // Opens below its anchor, or above when there is more room there; never taller than the room it has.
    const height = ref.current?.offsetHeight ?? 0;
    const below = window.innerHeight - rect.bottom;
    const above = height > below && rect.top > below;
    const vertical: CSSProperties = above ? { bottom: window.innerHeight - rect.top, maxHeight: rect.top } : { top: rect.bottom, maxHeight: below };
    const horizontal: CSSProperties = align === "end" ? { right: window.innerWidth - rect.right } : { left: rect.left };
    setStyle({ ...vertical, ...horizontal, overflowY: "auto" });
  }, [open, anchor, align]);
  if (!open) return null;
  return (
    <div ref={ref} className={cx(styles.popover, className)} style={style} role="dialog" aria-label={label}>
      {children}
    </div>
  );
}

export function Dialog(props: { open: boolean; onClose: () => void; title: ReactNode; children?: ReactNode; actions: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useDismiss(props.open, props.onClose, ref, null);
  useEffect(() => {
    // The button marked for it, wherever it stands among the actions; otherwise the first one.
    if (props.open) (ref.current?.querySelector<HTMLElement>("[data-autofocus]") ?? ref.current?.querySelector<HTMLElement>("button"))?.focus();
  }, [props.open]);
  if (!props.open) return null;
  return (
    <div className={styles.scrim}>
      <div ref={ref} className={styles.dialog} role="alertdialog" aria-modal="true">
        <h2 className={styles.dialogTitle}>{props.title}</h2>
        {props.children && <div className={styles.dialogBody}>{props.children}</div>}
        <div className={styles.dialogActions}>{props.actions}</div>
      </div>
    </div>
  );
}

/** A panel sliding in from the right edge of the content area (formula sheets). */
export function SideSheet(props: { open: boolean; onClose: () => void; title: ReactNode; closeLabel: string; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useDismiss(props.open, props.onClose, ref, null);
  if (!props.open) return null;
  return (
    <aside ref={ref} className={styles.sheet} aria-label={typeof props.title === "string" ? props.title : undefined}>
      <header className={styles.sheetHeader}>
        <h2 className={styles.sheetTitle}>{props.title}</h2>
        <IconButton label={props.closeLabel} size="s" onClick={props.onClose}>
          <X />
        </IconButton>
      </header>
      <div className={styles.sheetBody}>{props.children}</div>
    </aside>
  );
}

export function Toast(props: { children: ReactNode; tone?: "neutral" | "success" | "danger"; action?: ReactNode }) {
  return (
    <div className={cx(styles.toast, styles[`toast-${props.tone ?? "neutral"}`])} role="status">
      <span>{props.children}</span>
      {props.action}
    </div>
  );
}

export interface SplitPaneProps {
  left: ReactNode;
  right: ReactNode;
  /** Width of the left pane in pixels. */
  size: number;
  onSizeChange: (size: number) => void;
  min: number;
  max: number;
  label: string;
}

/** Two zones separated by a divider that can be dragged, or moved with the arrow keys, within limits. */
export function SplitPane({ left, right, size, onSizeChange, min, max, label }: SplitPaneProps) {
  const clamp = useCallback((value: number) => Math.min(max, Math.max(min, value)), [min, max]);
  const start = (event: ReactPointerEvent<HTMLDivElement>) => {
    event.preventDefault();
    const origin = event.clientX - size;
    const move = (e: PointerEvent) => onSizeChange(clamp(e.clientX - origin));
    const stop = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", stop);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", stop);
  };
  return (
    <div className={styles.split} data-print="flow" style={{ "--left": `${clamp(size)}px` } as CSSProperties}>
      <div className={styles.splitLeft} data-print="hide" data-scroll>{left}</div>
      <div
        className={styles.splitter}
        role="separator"
        data-print="hide"
        aria-orientation="vertical"
        aria-label={label}
        aria-valuenow={Math.round(size)}
        aria-valuemin={min}
        aria-valuemax={max}
        tabIndex={0}
        onPointerDown={start}
        onKeyDown={(event) => {
          if (event.key === "ArrowLeft") onSizeChange(clamp(size - 16));
          if (event.key === "ArrowRight") onSizeChange(clamp(size + 16));
        }}
      >
        <span />
      </div>
      <div className={styles.splitRight} data-print="flow" data-scroll>{right}</div>
    </div>
  );
}

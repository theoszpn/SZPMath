// The inspector: the only free-floating element. Draggable and resizable, always kept
// inside its container (the content area), so it never covers the sidebar or the top bar.
import { ArrowLeft, X } from "lucide-react";
import { useCallback, useEffect, useLayoutEffect, useRef, type PointerEvent as ReactPointerEvent, type ReactNode } from "react";
import { t } from "../i18n";
import { IconButton } from "./Button";
import { useDismiss } from "./overlay";
import styles from "./Inspector.module.css";

export interface InspectorRect {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface InspectorProps {
  open: boolean;
  onClose: () => void;
  onBack?: () => void;
  title: ReactNode;
  rect: InspectorRect;
  onRectChange: (rect: InspectorRect) => void;
  children: ReactNode;
  /** Changes when the inspector shows something else: it then moves off what was just clicked, if it covers it. */
  viewKey?: string;
}

const GAP = 12;
/** What the student last pressed, and when: the element the inspector must not hide. */
const pressed: { element: Element | null; at: number } = { element: null, at: 0 };
/** When a value or a word was last opened from the keyboard. */
let keyed = 0;
if (typeof window !== "undefined") {
  window.addEventListener(
    "keydown",
    (event) => {
      if ((event.key === "Enter" || event.key === " ") && event.target instanceof Element && event.target.closest("[data-v], [data-concept], [data-proxy], [role=gridcell], [data-point]")) keyed = Date.now();
    },
    true,
  );
  window.addEventListener("pointerdown", (event) => { pressed.element = event.target as Element; pressed.at = Date.now(); }, true);
}

const MIN = { width: 260, height: 160 };
const MARGIN = 8;

function clamp(rect: InspectorRect, bounds: { width: number; height: number }): InspectorRect {
  const width = Math.min(Math.max(rect.width, MIN.width), Math.max(MIN.width, bounds.width - 2 * MARGIN));
  const height = Math.min(Math.max(rect.height, MIN.height), Math.max(MIN.height, bounds.height - 2 * MARGIN));
  const x = Math.min(Math.max(rect.x, MARGIN), Math.max(MARGIN, bounds.width - width - MARGIN));
  const y = Math.min(Math.max(rect.y, MARGIN), Math.max(MARGIN, bounds.height - height - MARGIN));
  return { x, y, width, height };
}

export function Inspector({ open, onClose, onBack, title, rect, onRectChange, children, viewKey }: InspectorProps) {
  const ref = useRef<HTMLElement>(null);
  useDismiss(open, onClose, ref, null, false);

  const bounds = useCallback(() => {
    const parent = ref.current?.offsetParent as HTMLElement | null;
    return parent ? { width: parent.clientWidth, height: parent.clientHeight } : { width: window.innerWidth, height: window.innerHeight };
  }, []);

  // Opening on a value or a word must not hide it: the panel slides below it, above it, or beside it.
  const latest = useRef({ rect, onRectChange });
  latest.current = { rect, onRectChange };
  useLayoutEffect(() => {
    const panel = ref.current;
    const parent = panel?.offsetParent;
    if (!open || !panel || !parent) return;
    const focused = document.activeElement?.hasAttribute("data-proxy") ? document.querySelector("[data-kbd]") : document.activeElement;
    const target = Date.now() - pressed.at < 1000 ? pressed.element : focused;
    // The click lands on a glyph inside the value or the word: what must stay visible is the whole of it.
    const anchor = target?.closest("[data-v], [data-concept], [role='cell'], [role='gridcell'], button") ?? target;
    if (!anchor || anchor === document.body || panel.contains(anchor) || !parent.contains(anchor)) return;
    const [a, frame] = [anchor.getBoundingClientRect(), parent.getBoundingClientRect()];
    // The panel as laid out: its opening animation shrinks what `getBoundingClientRect` reports.
    const [left, top, width, height] = [frame.left + panel.offsetLeft, frame.top + panel.offsetTop, panel.offsetWidth, panel.offsetHeight];
    const p = { left, top, width, height, right: left + width, bottom: top + height };
    if (a.right < p.left || a.left > p.right || a.bottom < p.top || a.top > p.bottom) return;
    const current = latest.current.rect;
    const below = a.bottom - frame.top + GAP;
    const above = a.top - frame.top - GAP - p.height;
    if (below + p.height <= frame.height - MARGIN) latest.current.onRectChange({ ...current, y: below });
    else if (above >= MARGIN) latest.current.onRectChange({ ...current, y: above });
    else {
      const after = a.right - frame.left + GAP;
      const before = a.left - frame.left - GAP - p.width;
      if (after + p.width <= frame.width - MARGIN) latest.current.onRectChange({ ...current, x: after });
      else if (before >= MARGIN) latest.current.onRectChange({ ...current, x: before });
    }
  }, [open, viewKey]);

  // Opened from the keyboard, the panel takes it, so that what it says is next in line; closing gives it back.
  const from = useRef<HTMLElement | null>(null);
  useEffect(() => {
    if (!open || Date.now() - keyed > 1000) return;
    keyed = 0;
    const panel = ref.current;
    if (!panel || panel.contains(document.activeElement)) return;
    from.current = document.activeElement as HTMLElement | null;
    panel.focus({ preventScroll: true });
  }, [open, viewKey]);
  useEffect(() => {
    if (open) return;
    const back = from.current;
    from.current = null;
    if (back?.isConnected && (document.activeElement === document.body || !document.activeElement)) back.focus();
  }, [open]);

  // Stay inside the content area when it is resized.
  useEffect(() => {
    const parent = ref.current?.offsetParent;
    if (!open || !parent) return;
    const observer = new ResizeObserver(() => {
      const next = clamp(rect, bounds());
      if (next.x !== rect.x || next.y !== rect.y || next.width !== rect.width || next.height !== rect.height) onRectChange(next);
    });
    observer.observe(parent);
    return () => observer.disconnect();
  }, [open, rect, bounds, onRectChange]);

  const drag = (mode: "move" | "resize") => (event: ReactPointerEvent<HTMLElement>) => {
    if ((event.target as HTMLElement).closest("button")) return;
    event.preventDefault();
    const start = { x: event.clientX, y: event.clientY, rect };
    const move = (e: PointerEvent) => {
      const dx = e.clientX - start.x;
      const dy = e.clientY - start.y;
      onRectChange(
        clamp(
          mode === "move"
            ? { ...start.rect, x: start.rect.x + dx, y: start.rect.y + dy }
            : { ...start.rect, width: start.rect.width + dx, height: start.rect.height + dy },
          bounds(),
        ),
      );
    };
    const stop = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", stop);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", stop);
  };

  if (!open) return null;
  return (
    <aside ref={ref} tabIndex={-1} className={styles.inspector} data-tour="inspector" style={{ left: rect.x, top: rect.y, width: rect.width, height: rect.height }} aria-label={t("ui.inspector.title")}>
      <header className={styles.header} onPointerDown={drag("move")}>
        <IconButton size="s" label={t("ui.inspector.back")} disabled={!onBack} onClick={onBack}>
          <ArrowLeft />
        </IconButton>
        <span className={styles.title}>{title}</span>
        <IconButton size="s" label={t("ui.inspector.close")} onClick={onClose}>
          <X />
        </IconButton>
      </header>
      <div className={styles.body}>{children}</div>
      <span className={styles.grip} onPointerDown={drag("resize")} aria-hidden />
    </aside>
  );
}

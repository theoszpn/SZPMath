// The inspector: the only free-floating element. Draggable and resizable, always kept
// inside its container (the content area), so it never covers the sidebar or the top bar.
import { ArrowLeft, X } from "lucide-react";
import { useCallback, useEffect, useRef, type PointerEvent as ReactPointerEvent, type ReactNode } from "react";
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

export function Inspector({ open, onClose, onBack, title, rect, onRectChange, children }: InspectorProps) {
  const ref = useRef<HTMLElement>(null);
  useDismiss(open, onClose, ref, null, false);

  const bounds = useCallback(() => {
    const parent = ref.current?.offsetParent as HTMLElement | null;
    return parent ? { width: parent.clientWidth, height: parent.clientHeight } : { width: window.innerWidth, height: window.innerHeight };
  }, []);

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
    <aside ref={ref} className={styles.inspector} style={{ left: rect.x, top: rect.y, width: rect.width, height: rect.height }} aria-label={t("ui.inspector.title")}>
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

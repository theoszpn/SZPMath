// Shared overlay behaviour. Open overlays form a stack in the order they were opened:
// Escape closes the topmost one, and the shell asks "retour à l'accueil" only when the
// stack is empty (SPEC §9.7).
import { useEffect, useRef, type RefObject } from "react";

interface Entry {
  close: () => void;
}

const stack: Entry[] = [];

/** True when at least one overlay is open. */
export function hasOpenOverlay(): boolean {
  return stack.length > 0;
}

/** Closes the topmost overlay. Returns false when there was none. */
export function closeTopOverlay(): boolean {
  const top = stack[stack.length - 1];
  if (!top) return false;
  top.close();
  return true;
}

/** Registers an open overlay: Escape (through the stack) and, optionally, outside clicks close it. */
export function useDismiss(open: boolean, onClose: () => void, ref: RefObject<HTMLElement | null>, anchor: HTMLElement | null, closeOnOutside = true): void {
  // The latest callback and anchor are read through refs, so re-renders never reorder the stack.
  const latest = useRef({ onClose, anchor });
  latest.current = { onClose, anchor };
  useEffect(() => {
    if (!open) return;
    const entry: Entry = { close: () => latest.current.onClose() };
    stack.push(entry);
    const onPointerDown = (event: PointerEvent) => {
      const target = event.target as Node;
      if (!closeOnOutside || ref.current?.contains(target) || latest.current.anchor?.contains(target)) return;
      if (stack[stack.length - 1] === entry) entry.close();
    };
    document.addEventListener("pointerdown", onPointerDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      const index = stack.indexOf(entry);
      if (index >= 0) stack.splice(index, 1);
    };
  }, [open, ref, closeOnOutside]);
}

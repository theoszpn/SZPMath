// What a page remembers between visits (its input), kept with the other local state.
import { useCallback } from "react";
import { useStore } from "../state/store";

export function usePageState<T>(pageId: string, initial: T): [T, (next: T) => void] {
  const stored = useStore((s) => s.pages[pageId]) as T | undefined;
  const setPage = useStore((s) => s.setPage);
  const set = useCallback((next: T) => setPage(pageId, next), [pageId, setPage]);
  return [stored ?? initial, set];
}

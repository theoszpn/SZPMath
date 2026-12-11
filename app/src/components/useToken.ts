import { useLayoutEffect, useState, type RefObject } from "react";
import { useStore } from "../state/store";

const read = (element: Element, name: string) => getComputedStyle(element).getPropertyValue(name).trim();

/** The resolved value of a CSS token at an element, for libraries that need a real colour, not a var(). */
export function useToken(ref: RefObject<HTMLElement | null>, name: string): string {
  const theme = useStore((s) => s.theme);
  const [value, setValue] = useState(() => read(document.documentElement, name));
  useLayoutEffect(() => {
    if (ref.current) setValue(read(ref.current, name));
  }, [ref, name, theme]);
  return value;
}

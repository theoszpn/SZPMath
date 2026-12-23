// A box that scrolls sideways must take the keyboard, so that the arrows can scroll it. It is made a
// Tab stop only while something is actually out of view.
import { useEffect, useRef } from "react";

export function useScrollFocus<T extends HTMLElement>(label: string) {
  const ref = useRef<T>(null);
  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const update = () => {
      const scrolls = element.scrollWidth > element.clientWidth + 1 || element.scrollHeight > element.clientHeight + 1;
      if (scrolls) {
        element.setAttribute("tabindex", "0");
        element.setAttribute("role", "group");
        element.setAttribute("aria-label", label);
        element.setAttribute("data-scroll", "");
      } else for (const name of ["tabindex", "role", "aria-label", "data-scroll"]) element.removeAttribute(name);
    };
    update();
    const observer = new ResizeObserver(update);
    observer.observe(element);
    if (element.firstElementChild) observer.observe(element.firstElementChild);
    return () => observer.disconnect();
  }, [label]);
  return ref;
}

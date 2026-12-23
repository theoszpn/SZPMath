// The keyboard's way to the values that are written inside a formula or a step title (SPEC §9.7).
// Those values live in typeset markup that assistive technology does not see, so each gets a button
// of its own here, hidden from view: one Tab stop for the whole set, the arrows move inside it, and
// the value being pointed at is ringed where it is written.
import { useState, type KeyboardEvent } from "react";

export function ValueKeys({ items, label, target }: { items: string[]; label: string; /** The element that item `index` stands for. */ target: (index: number) => HTMLElement | null }) {
  const [active, setActive] = useState(0);
  const current = Math.min(active, items.length - 1);
  if (items.length === 0) return null;
  const move = (event: KeyboardEvent<HTMLButtonElement>, index: number) => {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    const next =
      event.key === "ArrowRight" || event.key === "ArrowDown" ? Math.min(items.length - 1, index + 1)
      : event.key === "ArrowLeft" || event.key === "ArrowUp" ? Math.max(0, index - 1)
      : event.key === "Home" ? 0
      : event.key === "End" ? items.length - 1
      : undefined;
    if (next === undefined) return;
    event.preventDefault();
    (event.currentTarget.parentElement?.children[next] as HTMLElement | undefined)?.focus();
  };
  return (
    <span className="sr-only" role="group" aria-label={label} data-print="hide">
      {items.map((item, i) => (
        <button
          key={i}
          type="button"
          data-proxy
          tabIndex={i === current ? 0 : -1}
          onFocus={() => {
            setActive(i);
            const element = target(i);
            element?.setAttribute("data-kbd", "");
            element?.scrollIntoView({ block: "nearest", inline: "nearest" });
          }}
          onBlur={() => target(i)?.removeAttribute("data-kbd")}
          onClick={() => target(i)?.click()}
          onKeyDown={(event) => move(event, i)}
        >
          {item}
        </button>
      ))}
    </span>
  );
}

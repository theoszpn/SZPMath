// The top bar of a module: its pages as a pill bar (ReactBits Pill Nav, restyled with tokens).
// Pills use short titles; pages that still do not fit are reached through a final "+ N pages" pill.
import { ChevronDown, LayoutList } from "lucide-react";
import { useLayoutEffect, useRef, useState, type ComponentProps } from "react";
import { Link, useNavigate } from "react-router-dom";
import { IconButton } from "../components/Button";
import { cx } from "../components/cx";
import { Popover, Tag } from "../components/Surface";
import { moduleTitleKey, pagePath, pageTitleKey, type PageEntry } from "../curriculum/registry";
import { hasKey, t } from "../i18n";
import { resolveTheme, useStore } from "../state/store";
import PillNav from "../vendor/react-bits/PillNav";
import styles from "./Shell.module.css";

function RouterLink({ href, ...rest }: ComponentProps<"a">) {
  return <Link to={href ?? "/"} {...rest} />;
}

// Pill Nav takes its colours from CSS variables: point them at the design tokens.
const PILL_STYLE = {
  "--pn-surface": "var(--color-fill)",
  "--pn-solid": "var(--color-fill)",
  "--pn-pill": "var(--accent-tint-strong)",
  "--pn-pill-ink": "var(--accent-ink)",
  "--pn-pill-shadow": "none",
  "--pn-dot": "var(--accent)",
  "--pn-strong": "var(--color-text)",
  "--pn-text": "var(--color-text-secondary)",
  "--pn-tile": "transparent",
  "--pn-tile-rim": "none",
  "--pn-ring": "var(--accent)",
  "--pn-row-hover": "var(--color-fill-hover)",
} as React.CSSProperties;

/** The label of a page's pill: its short title when the locale gives one. */
const pillLabel = (page: PageEntry) => {
  const key = pageTitleKey(page);
  return t(hasKey(`${key}.short`) ? `${key}.short` : key);
};

// Pill Nav's own spacing at size "sm": the padding inside a pill and the gap to the next one.
const PILL_EXTRA = 27;
const NAV_PADDING = 6;
/** Room kept for the "+ N pages" pill. */
const MORE_WIDTH = 120;

const canvas = document.createElement("canvas").getContext("2d");

/** The width of a pill, from its label measured in the font of the app. */
function pillWidth(label: string): number {
  if (!canvas) return PILL_EXTRA + label.length * 7;
  const { fontSize, fontFamily } = getComputedStyle(document.body);
  canvas.font = `${fontSize} ${fontFamily}`;
  return Math.ceil(canvas.measureText(label).width) + PILL_EXTRA;
}

export function PillBar(props: { pages: PageEntry[]; current: PageEntry }) {
  const theme = useStore((s) => resolveTheme(s.theme));
  const host = useRef<HTMLDivElement>(null);
  const more = useRef<HTMLButtonElement>(null);
  const [available, setAvailable] = useState(1200);
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  useLayoutEffect(() => {
    const element = host.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setAvailable(element.clientWidth));
    observer.observe(element);
    setAvailable(element.clientWidth);
    return () => observer.disconnect();
  }, []);

  // Keep as many pills as fit, in the module's order, always including the current page.
  const widths = new Map(props.pages.map((p) => [p.id, pillWidth(pillLabel(p))]));
  const room = available - NAV_PADDING;
  let shown = props.pages;
  if (props.pages.reduce((sum, p) => sum + widths.get(p.id)!, 0) > room) {
    let used = MORE_WIDTH + widths.get(props.current.id)!;
    let full = false;
    shown = props.pages.filter((p) => {
      if (p.id === props.current.id) return true;
      full ||= used + widths.get(p.id)! > room;
      if (!full) used += widths.get(p.id)!;
      return !full;
    });
  }
  const hidden = props.pages.filter((p) => !shown.includes(p));

  return (
    <div className={styles.pillRow}>
    <IconButton size="s" label={t("shell.overview", { module: t(moduleTitleKey(props.current.module)) })} onClick={() => navigate(`/m/${props.current.module}/apercu`)}>
      <LayoutList />
    </IconButton>
    <div ref={host} className={styles.pillHost}>
      <PillNav
        key={`${theme}-${props.current.module}-${shown.map((p) => p.id).join()}`}
        items={shown.map((p) => ({ label: pillLabel(p), href: pagePath(p) }))}
        activeHref={pagePath(props.current)}
        linkComponent={RouterLink}
        theme={theme}
        size="sm"
        layout="joined"
        surface="none"
        itemStyle="pill"
        hoverEffect="none"
        indicator="pill"
        collapse="never"
        intro={false}
        ariaLabel={t("shell.pages")}
        className={styles.pillNav}
        style={PILL_STYLE}
      />
      {hidden.length > 0 && (
        <>
          <button ref={more} type="button" className={cx(styles.morePill, open && styles.morePillOpen)} onClick={() => setOpen(!open)} aria-haspopup="dialog" aria-expanded={open} aria-label={t("shell.more.label", { count: hidden.length })}>
            {t("shell.more", { count: hidden.length })}
            <ChevronDown aria-hidden />
          </button>
          <Popover open={open} onClose={() => setOpen(false)} anchor={more.current} align="end" label={t("shell.more.title")}>
            {hidden.map((page) => (
              <button key={page.id} type="button" className={styles.menuItem} onClick={() => { navigate(pagePath(page)); setOpen(false); }}>
                {t(pageTitleKey(page))}
                {page.labels?.map((label) => <Tag key={label} tone="note">{t(`label.${label}`)}</Tag>)}
              </button>
            ))}
          </Popover>
        </>
      )}
    </div>
    </div>
  );
}

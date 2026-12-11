// The top bar of a module: its pages as a pill bar (ReactBits Pill Nav, restyled with tokens).
// Pages that do not fit are reached through a final "Plus" pill.
import { ChevronDown } from "lucide-react";
import { useLayoutEffect, useRef, useState, type ComponentProps } from "react";
import { Link, useNavigate } from "react-router-dom";
import { cx } from "../components/cx";
import { Popover, Tag } from "../components/Surface";
import { pagePath, pageTitleKey, type PageEntry } from "../curriculum/registry";
import { t } from "../i18n";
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

/** Rough width of a pill for a label, used to decide how many fit. */
const pillWidth = (label: string) => 30 + label.length * 7.1;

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

  // Keep as many pills as fit, always including the current page.
  const moreWidth = 96;
  let used = 0;
  const shown: PageEntry[] = [];
  const total = props.pages.reduce((sum, p) => sum + pillWidth(t(pageTitleKey(p))), 0);
  for (const page of props.pages) {
    const width = pillWidth(t(pageTitleKey(page)));
    if (total <= available || used + width <= available - moreWidth) {
      shown.push(page);
      used += width;
    }
  }
  if (!shown.includes(props.current)) shown[shown.length - 1] = props.current;
  const hidden = props.pages.filter((p) => !shown.includes(p));

  return (
    <div ref={host} className={styles.pillHost}>
      <PillNav
        key={`${theme}-${props.current.module}-${shown.map((p) => p.id).join()}`}
        items={shown.map((p) => ({ label: t(pageTitleKey(p)), href: pagePath(p) }))}
        activeHref={pagePath(props.current)}
        linkComponent={RouterLink}
        theme={theme}
        size="sm"
        layout="joined"
        surface="none"
        itemStyle="pill"
        hoverEffect="glide"
        indicator="pill"
        collapse="never"
        intro={false}
        ariaLabel={t("shell.pages")}
        className={styles.pillNav}
        style={PILL_STYLE}
      />
      {hidden.length > 0 && (
        <>
          <button ref={more} type="button" className={cx(styles.morePill, open && styles.morePillOpen)} onClick={() => setOpen(!open)}>
            {t("shell.more")}
            <ChevronDown aria-hidden />
          </button>
          <Popover open={open} onClose={() => setOpen(false)} anchor={more.current} align="end" label={t("shell.more")}>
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
  );
}

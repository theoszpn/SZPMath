// The frame every module page shares: header (title, labels, favourite, mode, formulas, export)
// above an input zone and an output zone separated by a limited, draggable divider (SPEC §9.4).
import { Download, Hammer, SquareFunction, Star } from "lucide-react";
import { useRef, useState, type ReactNode } from "react";
import { Button, IconButton } from "../components/Button";
import { Segmented } from "../components/Choice";
import { EmptyState } from "../components/Feedback";
import { Popover, SplitPane, Tag } from "../components/Surface";
import { pagePath, pagePurposeKey, pageTitleKey, type PageEntry } from "../curriculum/registry";
import { t } from "../i18n";
import { useStore } from "../state/store";
import styles from "./Shell.module.css";

export type PageMode = "explanation" | "practice";

const LIMITS = { min: 280, max: 520, solver: 360, data: 440 };
/** On a window this wide the form starts as wide as a data form: there is room, and the shortcut shows. */
const WIDE_WINDOW = "(min-width: 100em)";

export function PageHeader(props: { page: PageEntry; mode: PageMode; onModeChange: (mode: PageMode) => void; onFormulas?: () => void; onExport?: (format: "pdf" | "png") => void }) {
  const [exporting, setExporting] = useState(false);
  const exportButton = useRef<HTMLSpanElement>(null);
  const path = pagePath(props.page);
  const favourite = useStore((s) => s.favourites.includes(path));
  const toggleFavourite = useStore((s) => s.toggleFavourite);
  return (
    <header className={styles.pageHeader} data-print="hide">
      <h1 className={styles.pageTitle}>{t(pageTitleKey(props.page))}</h1>
      {props.page.labels?.map((label) => <Tag key={label} tone="note">{t(`label.${label}`)}</Tag>)}
      <IconButton label={t(favourite ? "page.header.favourite.remove" : "page.header.favourite.add")} active={favourite} onClick={() => toggleFavourite(path)}>
        <Star fill={favourite ? "currentColor" : "none"} />
      </IconButton>
      <span className={styles.grow} />
      {props.page.type !== "visual" && (
        <span data-tour="mode">
          <Segmented
            label={t("page.header.mode")}
            value={props.mode}
            onChange={props.onModeChange}
            options={[
              { value: "explanation", label: t("page.header.mode.explanation") },
              { value: "practice", label: t("page.header.mode.practice") },
            ]}
          />
        </span>
      )}
      {/* A visual page has no formula sheet and nothing to export: it shows no button that could never work. */}
      {(props.onFormulas || props.page.type !== "visual") && (
        <Button variant="ghost" icon={<SquareFunction />} disabled={!props.onFormulas} onClick={props.onFormulas} data-tour="formulas">
          {t("page.header.formulas")}
        </Button>
      )}
      {(props.onExport || props.page.type !== "visual") && (
        <span ref={exportButton} data-tour="export">
          <Button variant="ghost" icon={<Download />} disabled={!props.onExport} onClick={() => setExporting(!exporting)}>
            {t("page.header.export")}
          </Button>
        </span>
      )}
      <Popover open={exporting} onClose={() => setExporting(false)} anchor={exportButton.current} align="end" label={t("page.header.export")}>
        {(["pdf", "png"] as const).map((format) => (
          <button key={format} type="button" className={styles.menuItem} onClick={() => { setExporting(false); props.onExport?.(format); }}>
            {t(`page.header.export.${format}`)}
          </button>
        ))}
      </Popover>
      <p className={styles.pagePurpose} data-testid="page-purpose">{t(pagePurposeKey(props.page))}</p>
    </header>
  );
}

/** Input zone on the left, output zone on the right. The inspector floats inside `overlay`. */
export function PageBody(props: { page: PageEntry; input: ReactNode; output: ReactNode; overlay?: ReactNode }) {
  const stored = useStore((s) => s.inputWidth[props.page.type]);
  const set = useStore((s) => s.set);
  const inputWidth = useStore((s) => s.inputWidth);
  const size = stored ?? (props.page.type === "data" || window.matchMedia(WIDE_WINDOW).matches ? LIMITS.data : LIMITS.solver);
  return (
    <div className={styles.pageBody} data-print="flow">
      <SplitPane
        size={size}
        min={LIMITS.min}
        max={LIMITS.max}
        label={t("page.divider")}
        onSizeChange={(next) => set({ inputWidth: { ...inputWidth, [props.page.type]: next } })}
        left={<div className={styles.zoneInput}>{props.input}</div>}
        right={<div className={styles.zoneOutput} data-print="flow" data-output>{props.output}</div>}
      />
      {props.overlay}
    </div>
  );
}

/** Shown for a page that is declared in the registry but not built yet. */
export function BuildingPage(props: { page: PageEntry }) {
  const [mode, setMode] = useState<PageMode>("explanation");
  return (
    <>
      <PageHeader page={props.page} mode={mode} onModeChange={setMode} />
      <div className={styles.pageBody}>
        <div className={styles.zoneOutput}>
          <EmptyState icon={<Hammer />} title={t("page.building.title")}>
            {t("page.building.body")}
          </EmptyState>
        </div>
      </div>
    </>
  );
}

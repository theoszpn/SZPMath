// The frame every module page shares: header (title, labels, favourite, mode, formulas, export)
// above an input zone and an output zone separated by a limited, draggable divider (SPEC §9.4).
import { Download, Hammer, SquareFunction, Star } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Button, IconButton } from "../components/Button";
import { Segmented } from "../components/Choice";
import { EmptyState } from "../components/Feedback";
import { SplitPane, Tag } from "../components/Surface";
import { pagePath, pageTitleKey, type PageEntry } from "../curriculum/registry";
import { t } from "../i18n";
import { useStore } from "../state/store";
import styles from "./Shell.module.css";

export type PageMode = "explanation" | "practice";

const LIMITS = { min: 280, max: 520, solver: 360, data: 440 };

export function PageHeader(props: { page: PageEntry; mode: PageMode; onModeChange: (mode: PageMode) => void; onFormulas?: () => void; onExport?: () => void }) {
  const path = pagePath(props.page);
  const favourite = useStore((s) => s.favourites.includes(path));
  const toggleFavourite = useStore((s) => s.toggleFavourite);
  return (
    <header className={styles.pageHeader}>
      <h1 className={styles.pageTitle}>{t(pageTitleKey(props.page))}</h1>
      {props.page.labels?.map((label) => <Tag key={label} tone="note">{t(`label.${label}`)}</Tag>)}
      <IconButton label={t(favourite ? "page.header.favourite.remove" : "page.header.favourite.add")} active={favourite} onClick={() => toggleFavourite(path)}>
        <Star fill={favourite ? "currentColor" : "none"} />
      </IconButton>
      <span className={styles.grow} />
      {props.page.type !== "visual" && (
        <Segmented
          label={t("page.header.mode")}
          value={props.mode}
          onChange={props.onModeChange}
          options={[
            { value: "explanation", label: t("page.header.mode.explanation") },
            { value: "practice", label: t("page.header.mode.practice") },
          ]}
        />
      )}
      <Button variant="ghost" icon={<SquareFunction />} disabled={!props.onFormulas} onClick={props.onFormulas}>
        {t("page.header.formulas")}
      </Button>
      <Button variant="ghost" icon={<Download />} disabled={!props.onExport} onClick={props.onExport}>
        {t("page.header.export")}
      </Button>
    </header>
  );
}

/** Input zone on the left, output zone on the right. The inspector floats inside `overlay`. */
export function PageBody(props: { page: PageEntry; input: ReactNode; output: ReactNode; overlay?: ReactNode }) {
  const stored = useStore((s) => s.inputWidth[props.page.type]);
  const set = useStore((s) => s.set);
  const inputWidth = useStore((s) => s.inputWidth);
  const size = stored ?? (props.page.type === "data" ? LIMITS.data : LIMITS.solver);
  return (
    <div className={styles.pageBody}>
      <SplitPane
        size={size}
        min={LIMITS.min}
        max={LIMITS.max}
        label={t("page.divider")}
        onSizeChange={(next) => set({ inputWidth: { ...inputWidth, [props.page.type]: next } })}
        left={<div className={styles.zoneInput}>{props.input}</div>}
        right={<div className={styles.zoneOutput}>{props.output}</div>}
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

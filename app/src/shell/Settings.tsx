import { BookOpen, ChartNoAxesColumn } from "lucide-react";
import { useState } from "react";
import { Button } from "../components/Button";
import { Segmented, Switch } from "../components/Choice";
import { EmptyState } from "../components/Feedback";
import { Select } from "../components/Field";
import { Card, Dialog } from "../components/Surface";
import { engine } from "../engine/client";
import { t } from "../i18n";
import { useStore, type SystemDisplay, type Theme } from "../state/store";
import styles from "./Shell.module.css";

const DECIMALS = ["1", "2", "3", "4", "5", "6"].map((value) => ({ value, label: t("settings.rounding.decimals", { count: value }) }));

export function Settings() {
  const { theme, systemDisplay, rounding, chartGrid, set, reset } = useStore();
  const [confirm, setConfirm] = useState(false);
  const state = engine.getState();
  return (
    <div className={styles.column}>
      <h1 className={styles.pageTitle}>{t("settings.title")}</h1>
      <Card className={styles.settings}>
        <div className={styles.setting}>
          <span className={styles.settingLabel}>{t("settings.theme")}</span>
          <Segmented<Theme>
            label={t("settings.theme")}
            value={theme}
            onChange={(value) => set({ theme: value })}
            options={[
              { value: "light", label: t("settings.theme.light") },
              { value: "dark", label: t("settings.theme.dark") },
              { value: "system", label: t("settings.theme.system") },
            ]}
          />
        </div>
        <div className={styles.setting}>
          <span className={styles.settingLabel}>
            {t("settings.systemDisplay")}
            <small>{t("settings.systemDisplay.hint")}</small>
          </span>
          <Segmented<SystemDisplay>
            label={t("settings.systemDisplay")}
            value={systemDisplay}
            onChange={(value) => set({ systemDisplay: value })}
            options={[
              { value: "matrix", label: t("settings.systemDisplay.matrix") },
              { value: "brace", label: t("settings.systemDisplay.brace") },
            ]}
          />
        </div>
        <div className={styles.setting}>
          <span className={styles.settingLabel}>{t("settings.rounding")}</span>
          <span className={styles.settingPair}>
            <span className={styles.muted}>{t("settings.rounding.general")}</span>
            <Select label={t("settings.rounding.general")} value={String(rounding.general)} options={DECIMALS} onChange={(value) => set({ rounding: { ...rounding, general: Number(value) } })} />
            <span className={styles.muted}>{t("settings.rounding.probability")}</span>
            <Select label={t("settings.rounding.probability")} value={String(rounding.probability)} options={DECIMALS} onChange={(value) => set({ rounding: { ...rounding, probability: Number(value) } })} />
          </span>
        </div>
        <div className={styles.setting}>
          <span className={styles.settingLabel}>
            {t("settings.charts")}
            <small>{t("settings.charts.hint")}</small>
          </span>
          <Switch checked={chartGrid} onChange={(value) => set({ chartGrid: value })} label={t("settings.charts.grid")} />
        </div>
        <div className={styles.setting}>
          <span className={styles.settingLabel}>
            {t("settings.reset")}
            <small>{t("settings.reset.hint")}</small>
          </span>
          <Button variant="secondary" onClick={() => setConfirm(true)}>{t("settings.reset.action")}</Button>
        </div>
      </Card>
      <p className={styles.muted}>
        {t("settings.about", { version: __APP_VERSION__, sympy: state.status === "ready" ? state.versions.sympy : "…" })}
      </p>
      <Dialog
        open={confirm}
        onClose={() => setConfirm(false)}
        title={t("settings.reset.confirm.title")}
        actions={
          <>
            <Button onClick={() => setConfirm(false)}>{t("shell.cancel")}</Button>
            <Button variant="danger" onClick={() => { reset(); setConfirm(false); }}>{t("settings.reset.confirm.action")}</Button>
          </>
        }
      >
        {t("settings.reset.confirm.body")}
      </Dialog>
    </div>
  );
}

export function Glossary() {
  return (
    <div className={styles.column}>
      <h1 className={styles.pageTitle}>{t("glossary.title")}</h1>
      <Card>
        <EmptyState icon={<BookOpen />} title={t("glossary.empty.title")}>{t("glossary.empty.body")}</EmptyState>
      </Card>
    </div>
  );
}

export function Statistics() {
  return (
    <div className={styles.column}>
      <h1 className={styles.pageTitle}>{t("statistics.title")}</h1>
      <Card>
        <EmptyState icon={<ChartNoAxesColumn />} title={t("statistics.empty.title")}>{t("statistics.empty.body")}</EmptyState>
      </Card>
    </div>
  );
}

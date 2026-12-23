import { useEffect, useState } from "react";
import { Button } from "../components/Button";
import { Segmented, Switch } from "../components/Choice";
import { Kbd } from "../components/Feedback";
import { Select } from "../components/Field";
import { Card, Dialog } from "../components/Surface";
import { engine } from "../engine/client";
import { t } from "../i18n";
import { clearRecords } from "../platform/storage";
import { modifierName } from "../platform/keys";
import { canCheckForUpdate, checkForUpdate } from "../platform/update";
import { useStore, type SystemDisplay, type Theme } from "../state/store";
import { startTour } from "./Tour";
import { showWelcome } from "./welcome/Welcome";
import styles from "./Shell.module.css";

const DECIMALS = [1, 2, 3, 4, 5, 6].map((count) => ({ value: String(count), label: t("settings.rounding.decimals", { count }) }));

/** The shortcuts of SPEC §9.7: each row names what it does and the keys, a second pair after "or". */
function Shortcuts() {
  const mod = modifierName();
  const rows: [string, string[][]][] = [
    ["keys.search", [[mod, "K"]]],
    ["keys.action", [[mod, t("keys.enter")]]],
    ["keys.favourite", [[mod, "D"]]],
    ["keys.sidebar", [[mod, "B"]]],
    ["keys.history", [[t("keys.alt"), "←"], [t("keys.alt"), "→"]]],
    ["keys.close", [[t("keys.escape")]]],
  ];
  return (
    <section className={styles.shortcuts} aria-labelledby="shortcuts-title" data-testid="shortcuts">
      <h2 id="shortcuts-title" className={styles.settingsHeading}>{t("keys.title")}</h2>
      <Card className={styles.settings}>
        {rows.map(([key, combos]) => (
          <div key={key} className={styles.setting}>
            <span className={styles.settingLabel}>{t(key)}</span>
            <span className={styles.settingPair}>
              {combos.map((keys, i) => (
                <span key={i} className={styles.combo}>
                  {keys.map((name) => <Kbd key={name}>{name}</Kbd>)}
                </span>
              ))}
            </span>
          </div>
        ))}
      </Card>
    </section>
  );
}

export function Settings() {
  const { theme, systemDisplay, rounding, chartGrid, pinGraph, updateCheck, set, reset } = useStore();
  const [confirm, setConfirm] = useState(false);
  // The engine may become ready while the page is open: the version line follows it.
  const [state, setState] = useState(engine.getState());
  useEffect(() => {
    setState(engine.getState());
    return engine.subscribe(setState);
  }, []);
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
          <Switch checked={pinGraph} onChange={(value) => set({ pinGraph: value })} label={t("settings.charts.pin")} />
        </div>
        {canCheckForUpdate() && (
          <div className={styles.setting}>
            <span className={styles.settingLabel}>
              {t("settings.update")}
              <small>{t("settings.update.hint")}</small>
            </span>
            <Switch
              checked={updateCheck}
              onChange={(value) => {
                set({ updateCheck: value });
                if (value) void checkForUpdate();
              }}
              label={t("settings.update.check")}
            />
          </div>
        )}
        <div className={styles.setting}>
          <span className={styles.settingLabel}>
            {t("tour.replay.label")}
            <small>{t("tour.replay.hint")}</small>
          </span>
          <span data-tour="replay">
            <Button variant="secondary" onClick={(event) => startTour(event.currentTarget)}>{t("tour.replay.action")}</Button>
          </span>
        </div>
        <div className={styles.setting}>
          <span className={styles.settingLabel}>
            {t("welcome.replay.label")}
            <small>{t("welcome.replay.hint")}</small>
          </span>
          <span data-tour="welcome">
            <Button variant="secondary" onClick={(event) => showWelcome(event.currentTarget)}>{t("welcome.replay.action")}</Button>
          </span>
        </div>
        <div className={styles.setting}>
          <span className={styles.settingLabel}>
            {t("settings.reset")}
            <small>{t("settings.reset.hint")}</small>
          </span>
          <Button variant="secondary" onClick={() => setConfirm(true)}>{t("settings.reset.action")}</Button>
        </div>
      </Card>
      <Shortcuts />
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
            <Button variant="danger" onClick={() => { reset(); void clearRecords(); setConfirm(false); }}>{t("settings.reset.confirm.action")}</Button>
          </>
        }
      >
        {t("settings.reset.confirm.body")}
      </Dialog>
    </div>
  );
}

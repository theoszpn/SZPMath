// What each step asks. Every choice is stored and applied at once, so that its effect is seen.
import type { ReactNode } from "react";
import { Switch } from "../../components/Choice";
import { Select } from "../../components/Field";
import { MatrixDisplay, SystemDisplay } from "../../components/math/Display";
import { InlineMath } from "../../components/math/tex";
import { t } from "../../i18n";
import { formatNumber } from "../../i18n/format";
import { checkForUpdate } from "../../platform/update";
import { useStore, type SystemDisplay as Notation, type Theme } from "../../state/store";
import { Miniature } from "./Miniature";
import { Tiles } from "./Tiles";
import styles from "./welcome.module.css";

export function ThemeStep() {
  const theme = useStore((s) => s.theme);
  const set = useStore((s) => s.set);
  return (
    <Tiles<Theme>
      label={t("settings.theme")}
      className={styles.three}
      value={theme}
      onChange={(next) => set({ theme: next })}
      options={(["system", "light", "dark"] as const).map((value) => ({
        value,
        testId: `welcome-theme-${value}`,
        content: (
          <>
            <span className={styles.preview}>
              {value === "system" ? (
                <>
                  <Miniature theme="light" />
                  <span className={styles.half}>
                    <Miniature theme="dark" />
                  </span>
                </>
              ) : (
                <Miniature theme={value} />
              )}
            </span>
            <span className={styles.tileName}>{t(`settings.theme.${value}`)}</span>
          </>
        ),
      }))}
    />
  );
}

/** One small system, written both ways: the two tiles show what the choice changes. */
const SYSTEM = {
  matrix: [["2", "1", "5"], ["1", "-3", "-1"]],
  brace: [["2x", "+\\,y", "=\\,5"], ["x", "-\\,3y", "=\\,-1"]],
};

export function NotationStep() {
  const systemDisplay = useStore((s) => s.systemDisplay);
  const set = useStore((s) => s.set);
  return (
    <Tiles<Notation>
      label={t("settings.systemDisplay")}
      className={styles.two}
      value={systemDisplay}
      onChange={(next) => set({ systemDisplay: next })}
      options={(["matrix", "brace"] as const).map((value) => ({
        value,
        testId: `welcome-notation-${value}`,
        content: (
          <>
            <span className={styles.sample} aria-hidden>
              {value === "matrix" ? <MatrixDisplay rows={SYSTEM.matrix} augmented={1} /> : <SystemDisplay rows={SYSTEM.brace} />}
            </span>
            <span className={styles.tileName}>{t(`settings.systemDisplay.${value}`)}</span>
          </>
        ),
      }))}
    />
  );
}

const DECIMALS = [1, 2, 3, 4, 5, 6].map((count) => ({ value: String(count), label: t("settings.rounding.decimals", { count }) }));
/** An approximate value as the application writes it, with the decimals chosen. */
const approximately = (fraction: string, value: number, decimals: number) => `${fraction} \\approx ${formatNumber(value, decimals).replace(",", "{,}")}`;

export function RoundingStep() {
  const rounding = useStore((s) => s.rounding);
  const set = useStore((s) => s.set);
  return (
    <div className={styles.rows}>
      <Row label={t("settings.rounding.general")} hint={t("welcome.rounding.general")} testId="welcome-rounding-general">
        <span className={styles.value} data-sample>
          <InlineMath latex={approximately("\\dfrac{2}{3}", 2 / 3, rounding.general)} />
        </span>
        <Select label={t("settings.rounding.general")} value={String(rounding.general)} options={DECIMALS} onChange={(value) => set({ rounding: { ...rounding, general: Number(value) } })} />
      </Row>
      <Row label={t("settings.rounding.probability")} hint={t("welcome.rounding.probability")} testId="welcome-rounding-probability">
        <span className={styles.value} data-sample>
          <InlineMath latex={approximately("\\dfrac{1}{6}", 1 / 6, rounding.probability)} />
        </span>
        <Select label={t("settings.rounding.probability")} value={String(rounding.probability)} options={DECIMALS} onChange={(value) => set({ rounding: { ...rounding, probability: Number(value) } })} />
      </Row>
    </div>
  );
}

export function UpdateStep() {
  const updateCheck = useStore((s) => s.updateCheck);
  const set = useStore((s) => s.set);
  return (
    <div className={styles.rows}>
      <Row label={t("settings.update.check")} hint={t("settings.update.hint")} testId="welcome-update">
        <Switch
          checked={updateCheck}
          onChange={(value) => {
            set({ updateCheck: value });
            if (value) void checkForUpdate();
          }}
          label={<span className={styles.hidden}>{t("settings.update.check")}</span>}
        />
      </Row>
    </div>
  );
}

function Row({ label, hint, testId, children }: { label: string; hint: ReactNode; testId: string; children: ReactNode }) {
  return (
    <div className={styles.row} data-testid={testId}>
      <span className={styles.rowText}>
        <strong>{label}</strong>
        <small>{hint}</small>
      </span>
      <span className={styles.rowControl}>{children}</span>
    </div>
  );
}

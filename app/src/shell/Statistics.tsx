// The statistics page (SPEC §8.10): what the practice mode recorded, on this machine only.
import { ChartNoAxesColumn } from "lucide-react";
import { useMemo } from "react";
import { EmptyState, StatTile } from "../components/Feedback";
import { Card } from "../components/Surface";
import { pageTitleKey, visiblePages } from "../curriculum/registry";
import { t } from "../i18n";
import { formatNumber } from "../i18n/format";
import { summarise, useAttempts } from "../state/records";
import styles from "./Shell.module.css";

export function Statistics() {
  const attempts = useAttempts();
  const total = summarise(attempts);
  const byPage = useMemo(() => {
    const groups = new Map<string, typeof attempts>();
    for (const attempt of attempts) groups.set(attempt.page, [...(groups.get(attempt.page) ?? []), attempt]);
    return [...groups.entries()].map(([key, list]) => {
      const page = visiblePages.find((p) => `${p.module}/${p.id}` === key);
      return { key, title: page ? t(pageTitleKey(page)) : key, ...summarise(list) };
    });
  }, [attempts]);

  return (
    <div className={styles.column}>
      <h1 className={styles.pageTitle}>{t("statistics.title")}</h1>
      {attempts.length === 0 ? (
        <Card>
          <EmptyState icon={<ChartNoAxesColumn />} title={t("statistics.empty.title")}>
            {t("statistics.empty.body")}
          </EmptyState>
        </Card>
      ) : (
        <>
          <div className={styles.statTiles}>
            <StatTile label={t("statistics.answered")} value={total.answered} />
            <StatTile label={t("statistics.success")} value={Math.round(total.success * 100)} suffix=" %" />
          </div>
          <Card>
            <table className={styles.statTable} data-testid="statistics-table">
              <thead>
                <tr>
                  <th>{t("statistics.page")}</th>
                  <th>{t("statistics.answered")}</th>
                  <th>{t("statistics.success")}</th>
                </tr>
              </thead>
              <tbody>
                {byPage.map((row) => (
                  <tr key={row.key}>
                    <td>{row.title}</td>
                    <td>{formatNumber(row.answered)}</td>
                    <td>{formatNumber(Math.round(row.success * 100))} %</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </>
      )}
    </div>
  );
}

// The statistics page (SPEC §8.10): what the practice mode recorded, on this machine only.
// Totals, activity over the last weeks, success per module and per page with its recent trend,
// the weakest concepts with their glossary entry and pages, and the recent sessions.
import { ChartNoAxesColumn, Minus, TrendingDown, TrendingUp } from "lucide-react";
import { useMemo, useState, type CSSProperties } from "react";
import { Link } from "react-router-dom";
import { Button } from "../components/Button";
import { EmptyState, StatTile } from "../components/Feedback";
import { Select } from "../components/Field";
import { Card, Dialog } from "../components/Surface";
import { concept } from "../content/glossary";
import { findPage, moduleTitleKey, pagePath, pageTitleKey, visibleModules, visiblePages, type ModuleId, type PageEntry } from "../curriculum/registry";
import { t } from "../i18n";
import { formatDate, formatNumber, percent } from "../i18n/format";
import { clearAttempts } from "../platform/storage";
import { useAttempts } from "../state/records";
import { byModule, byPage, sessions, summarise, weakestConcepts, weeklyActivity, type Trend } from "../state/statistics";
import styles from "./Shell.module.css";

const pageOf = (key: string): PageEntry | undefined => findPage(...(key.split("/") as [string, string]));
const share = (value: number | null) => (value === null ? t("statistics.none") : `${formatNumber(percent(value))} %`);

type Filter = ModuleId | "all";
const FILTERS: { value: Filter; label: string }[] = [{ value: "all", label: t("glossary.module.all") }, ...visibleModules.map((m) => ({ value: m.id as Filter, label: t(moduleTitleKey(m.id)) }))];

const TREND_ICON = { up: TrendingUp, down: TrendingDown, flat: Minus };

function TrendCell({ value }: { value: Trend | null }) {
  if (!value) return <span className={styles.muted}>{t("statistics.trend.none")}</span>;
  const Icon = TREND_ICON[value];
  return (
    <span className={styles.trend} data-trend={value}>
      <Icon aria-hidden />
      {t(`statistics.trend.${value}`)}
    </span>
  );
}

function PageLink({ page }: { page: PageEntry }) {
  return (
    <Link to={pagePath(page)} data-module={page.module} className={styles.pageLink}>
      <span className={styles.dot} />
      {t(pageTitleKey(page))}
    </Link>
  );
}

export function Statistics() {
  const attempts = useAttempts();
  const [filter, setFilter] = useState<Filter>("all");
  const [confirm, setConfirm] = useState(false);

  const total = useMemo(() => summarise(attempts), [attempts]);
  const pages = useMemo(
    () =>
      byPage(attempts)
        .map((stat) => ({ stat, page: pageOf(stat.key) }))
        .filter((row): row is { stat: (typeof row)["stat"]; page: PageEntry } => Boolean(row.page))
        .sort((a, b) => visiblePages.indexOf(a.page) - visiblePages.indexOf(b.page)),
    [attempts],
  );
  const modules = useMemo(() => {
    const stats = new Map(byModule(attempts).map((stat) => [stat.key, stat]));
    return visibleModules.flatMap((module) => {
      const stat = stats.get(module.id);
      return stat ? [{ module, stat, practised: pages.filter((row) => row.page.module === module.id).length }] : [];
    });
  }, [attempts, pages]);
  const weeks = useMemo(() => weeklyActivity(attempts, Date.now()), [attempts]);
  const busiest = Math.max(1, ...weeks.map((week) => week.answered));
  const weak = useMemo(() => weakestConcepts(attempts), [attempts]);
  const recent = useMemo(() => sessions(attempts), [attempts]);
  const shown = pages.filter((row) => filter === "all" || row.page.module === filter);

  return (
    <div className={styles.column}>
      <div className={styles.titleRow}>
        <h1 className={styles.pageTitle}>{t("statistics.title")}</h1>
        {attempts.length > 0 && (
          <Button variant="ghost" onClick={() => setConfirm(true)}>{t("statistics.reset")}</Button>
        )}
      </div>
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
            <StatTile label={t("statistics.success")} value={percent(total.success)} suffix=" %" />
            <StatTile label={t("statistics.firstTry")} value={percent(total.firstTry ?? 0)} suffix=" %" hint={t("statistics.firstTry.hint")} />
            <StatTile label={t("statistics.pages")} value={pages.length} hint={t("statistics.pages.hint")} />
          </div>

          <h2 className={styles.homeHeading}>{t("statistics.activity")}</h2>
          <Card>
            <ol className={styles.weeks} data-testid="statistics-activity" data-accent="brand">
              {weeks.map((week) => (
                <li key={week.start} className={styles.week} aria-label={t("statistics.activity.week", { date: formatDate(week.start), count: week.answered })}>
                  <span className={styles.weekCount} aria-hidden>{week.answered > 0 ? formatNumber(week.answered) : ""}</span>
                  <span className={styles.weekBar} style={{ "--share": week.answered / busiest } as CSSProperties} aria-hidden />
                  <span className={styles.weekLabel} aria-hidden>{formatDate(week.start)}</span>
                </li>
              ))}
            </ol>
          </Card>

          <h2 className={styles.homeHeading}>{t("statistics.byModule")}</h2>
          <Card>
            <table className={styles.statTable} data-testid="statistics-modules">
              <thead>
                <tr>
                  <th>{t("statistics.module")}</th>
                  <th>{t("statistics.answered")}</th>
                  <th>{t("statistics.success")}</th>
                  <th>{t("statistics.firstTry")}</th>
                  <th>{t("statistics.pages")}</th>
                </tr>
              </thead>
              <tbody>
                {modules.map(({ module, stat, practised }) => (
                  <tr key={module.id} data-module={module.id}>
                    <td>
                      <span className={styles.pageLink}><span className={styles.dot} />{t(moduleTitleKey(module.id))}</span>
                    </td>
                    <td>{formatNumber(stat.answered)}</td>
                    <td>
                      <span className={styles.meterCell}>
                        {share(stat.success)}
                        <span className={styles.meter} style={{ "--share": stat.success } as CSSProperties} aria-hidden />
                      </span>
                    </td>
                    <td>{share(stat.firstTry)}</td>
                    <td>{formatNumber(practised)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          <div className={styles.titleRow}>
            <h2 className={styles.homeHeading}>{t("statistics.byPage")}</h2>
            <Select<Filter> label={t("glossary.module")} value={filter} options={FILTERS} onChange={setFilter} />
          </div>
          <Card>
            {shown.length === 0 ? (
              <p className={styles.muted}>{t("statistics.byPage.none")}</p>
            ) : (
              <table className={styles.statTable} data-testid="statistics-table">
                <thead>
                  <tr>
                    <th>{t("statistics.page")}</th>
                    <th>{t("statistics.answered")}</th>
                    <th>{t("statistics.success")}</th>
                    <th>{t("statistics.firstTry")}</th>
                    <th>{t("statistics.trend")}</th>
                  </tr>
                </thead>
                <tbody>
                  {shown.map(({ stat, page }) => (
                    <tr key={stat.key}>
                      <td><PageLink page={page} /></td>
                      <td>{formatNumber(stat.answered)}</td>
                      <td>{share(stat.success)}</td>
                      <td>{share(stat.firstTry)}</td>
                      <td><TrendCell value={stat.trend} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>

          <h2 className={styles.homeHeading}>{t("statistics.weak")}</h2>
          <Card>
            {weak.length === 0 ? (
              <p className={styles.muted}>{t("statistics.weak.none")}</p>
            ) : (
              <table className={styles.statTable} data-testid="statistics-weak">
                <thead>
                  <tr>
                    <th>{t("statistics.concept")}</th>
                    <th>{t("statistics.answered")}</th>
                    <th>{t("statistics.success")}</th>
                    <th>{t("statistics.weak.pages")}</th>
                  </tr>
                </thead>
                <tbody>
                  {weak.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <Link to={`/glossaire/${item.id}`} className={styles.textLink} data-accent="brand">{concept(item.id)?.term ?? item.id}</Link>
                      </td>
                      <td>{formatNumber(item.answered)}</td>
                      <td>{share(item.success)}</td>
                      <td>
                        <span className={styles.chips}>
                          {item.pages.map(pageOf).filter((page): page is PageEntry => Boolean(page)).map((page) => <PageLink key={page.id} page={page} />)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>

          <h2 className={styles.homeHeading}>{t("statistics.sessions")}</h2>
          <Card>
            <table className={styles.statTable} data-testid="statistics-sessions">
              <thead>
                <tr>
                  <th>{t("statistics.session.date")}</th>
                  <th>{t("statistics.page")}</th>
                  <th>{t("statistics.answered")}</th>
                  <th>{t("statistics.success")}</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((session) => {
                  const page = pageOf(session.page);
                  return (
                    <tr key={session.start}>
                      <td>{formatDate(session.start, true)}</td>
                      <td>{page ? <PageLink page={page} /> : session.page}</td>
                      <td>{formatNumber(session.answered)}</td>
                      <td>{share(session.correct / session.answered)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </Card>
        </>
      )}
      <Dialog
        open={confirm}
        onClose={() => setConfirm(false)}
        title={t("statistics.reset.confirm.title")}
        actions={
          <>
            <Button onClick={() => setConfirm(false)}>{t("shell.cancel")}</Button>
            <Button variant="danger" onClick={() => { void clearAttempts(); setConfirm(false); }}>{t("settings.reset.confirm.action")}</Button>
          </>
        }
      >
        {t("statistics.reset.confirm.body")}
      </Dialog>
    </div>
  );
}

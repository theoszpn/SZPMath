// The home screen (SPEC §9.1): where the student left off, what to practise next, the modules
// with their progress, recent and favourite pages, and a summary of the practice results.
// Everything shown comes from what is recorded on this machine.
import { ArrowRight, BookOpen, ChartNoAxesColumn, Settings, X } from "lucide-react";
import { useMemo, type CSSProperties } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button, IconButton } from "../components/Button";
import { StatTile } from "../components/Feedback";
import { Logo } from "../components/Logo";
import { Card } from "../components/Surface";
import { findPage, moduleTitleKey, pagePath, pagesOf, pageTitleKey, visibleModules, visiblePages, type PageEntry } from "../curriculum/registry";
import { t } from "../i18n";
import { percent } from "../i18n/format";
import { openReleases, versionToAnnounce } from "../platform/update";
import { useAttempts } from "../state/records";
import { byModule, byPage, suggestion, summarise } from "../state/statistics";
import { useStore } from "../state/store";
import { MODULE_ICON } from "./icons";
import styles from "./Shell.module.css";

export function pageFromPath(path: string): PageEntry | undefined {
  const [, , module, id] = path.split("/");
  return findPage(module, id);
}
const pageFromKey = (key: string) => findPage(...(key.split("/") as [string, string]));
const keyOf = (page: PageEntry) => `${page.module}/${page.id}`;

/** Pages with a practice mode, in the order of the curriculum. */
const PRACTISABLE = visiblePages.filter((page) => page.ready && page.type !== "visual").map(keyOf);
/** Where a first visit starts: the page every other one was modelled on. */
const FIRST_PAGE = "/m/algebre/pivot-gauss";

/** A discreet line when a newer version exists (SPEC §8.11). It never appears by itself in the web build. */
export function UpdateNotice() {
  const latest = useStore((s) => s.updateLatest);
  const dismissed = useStore((s) => s.updateDismissed);
  const enabled = useStore((s) => s.updateCheck);
  const set = useStore((s) => s.set);
  const version = versionToAnnounce(latest, __APP_VERSION__, dismissed, enabled);
  if (!version) return null;
  return (
    <div className={styles.updateNotice} role="status" data-testid="update-notice" data-accent="brand">
      <span>{t("update.available", { version })}</span>
      <Button size="s" onClick={openReleases}>{t("update.open")}</Button>
      <IconButton size="s" label={t("update.dismiss")} onClick={() => set({ updateDismissed: latest })}>
        <X />
      </IconButton>
    </div>
  );
}

function PageRows(props: { paths: string[]; empty: string }) {
  const pages = props.paths.map((path) => ({ path, page: pageFromPath(path) })).filter((x) => x.page);
  return (
    <Card padded={false}>
      {pages.length === 0 ? (
        <p className={styles.cardEmpty}>{props.empty}</p>
      ) : (
        pages.map(({ path, page }) => (
          <Link key={path} to={path} data-module={page!.module} className={styles.recentRow}>
            <span className={styles.dot} />
            <span>{t(pageTitleKey(page!))}</span>
            <span className={styles.muted}>{t(moduleTitleKey(page!.module))}</span>
          </Link>
        ))
      )}
    </Card>
  );
}

export function Home() {
  const recents = useStore((s) => s.recents);
  const favourites = useStore((s) => s.favourites);
  const lastPage = useStore((s) => s.lastPage);
  const attempts = useAttempts();
  const navigate = useNavigate();

  const resume = recents[0] ? pageFromPath(recents[0]) : undefined;
  const total = useMemo(() => summarise(attempts), [attempts]);
  const pageStats = useMemo(() => byPage(attempts), [attempts]);
  const moduleStats = useMemo(() => new Map(byModule(attempts).map((stat) => [stat.key, stat])), [attempts]);
  const next = useMemo(() => {
    const found = suggestion(attempts, recents.map((path) => path.split("/").slice(2).join("/")), PRACTISABLE);
    const page = found && pageFromKey(found.page);
    return found && page ? { page, reason: found.reason, stat: pageStats.find((stat) => stat.key === found.page) } : undefined;
  }, [attempts, recents, pageStats]);
  // `useAttempts` starts empty and fills in: the welcome is shown only when nothing was ever opened.
  const firstRun = recents.length === 0 && attempts.length === 0;

  return (
    <div className={styles.column}>
      <h1 className={styles.homeBrand}>
        <Logo size={56} />
        {t("app.name")}
      </h1>
      <UpdateNotice />

      {firstRun ? (
        <Card className={styles.resume} data-testid="home-welcome">
          <div>
            <p className={styles.resumeTitle}>{t("home.welcome.title")}</p>
            <p className={styles.muted}>{t("home.welcome.body")}</p>
          </div>
          <Button size="l" variant="primary" icon={<ArrowRight />} onClick={() => navigate(FIRST_PAGE)}>
            {t("home.welcome.action")}
          </Button>
        </Card>
      ) : (
        <div className={styles.homeTop}>
          {resume && (
            <Card className={styles.resume} data-module={resume.module} data-testid="home-resume">
              <div>
                <p className={styles.eyebrow}>{t("home.resume.label")}</p>
                <p className={styles.resumeTitle}>{t(pageTitleKey(resume))}</p>
                <p className={styles.muted}>{t(moduleTitleKey(resume.module))}</p>
              </div>
              <Button size="l" icon={<ArrowRight />} onClick={() => navigate(recents[0]!)}>
                {t("home.resume")}
              </Button>
            </Card>
          )}
          {next && (
            <Card className={styles.resume} data-module={next.page.module} data-testid="home-suggestion">
              <div>
                <p className={styles.eyebrow}>{t("home.next.label")}</p>
                <p className={styles.resumeTitle}>{t(pageTitleKey(next.page))}</p>
                <p className={styles.muted}>{t(`home.next.${next.reason}`, { success: percent(next.stat?.success ?? 0) })}</p>
              </div>
              <Button size="l" icon={<ArrowRight />} onClick={() => navigate(pagePath(next.page))}>
                {t("home.next.action")}
              </Button>
            </Card>
          )}
        </div>
      )}

      <h2 className={styles.homeHeading}>{t("home.modules")}</h2>
      <div className={styles.moduleGrid}>
        {visibleModules.map((module) => {
          const Icon = MODULE_ICON[module.icon];
          const pages = pagesOf(module.id);
          const target = `/m/${module.id}/${lastPage[module.id] ?? pages[0]?.id}`;
          const stat = moduleStats.get(module.id);
          const practised = pageStats.filter((s) => s.key.startsWith(`${module.id}/`)).length;
          return (
            <Link key={module.id} to={target} data-module={module.id} data-testid="module-card" className={styles.moduleCard}>
              <span className={styles.moduleTile}><Icon aria-hidden /></span>
              <span className={styles.moduleName}>{t(moduleTitleKey(module.id))}</span>
              <span className={styles.muted}>{t(`${moduleTitleKey(module.id)}.summary`)}</span>
              <span className={styles.moduleCount}>{t("home.pages", { count: pages.length })}</span>
              {stat && (
                <span className={styles.moduleProgress} data-testid="module-progress">
                  <span className={styles.meter} style={{ "--share": stat.success } as CSSProperties} aria-hidden />
                  <span>{t("home.module.progress", { count: practised, success: percent(stat.success) })}</span>
                </span>
              )}
            </Link>
          );
        })}
      </div>

      <div className={styles.homeSplit}>
        <section>
          <h2 className={styles.homeHeading}>{t("home.recents")}</h2>
          <PageRows paths={recents} empty={t("shell.recents.empty")} />
        </section>
        <section>
          <h2 className={styles.homeHeading}>{t("home.favourites")}</h2>
          <PageRows paths={favourites} empty={t("home.favourites.empty")} />
        </section>
      </div>

      <section className={styles.homeSection} data-testid="home-practice">
        <h2 className={styles.homeHeading}>{t("home.practice")}</h2>
        {attempts.length === 0 ? (
          <p className={styles.muted}>{t("home.practice.empty")}</p>
        ) : (
          <div className={styles.tiles}>
            <StatTile label={t("home.practice.attempts")} value={total.answered} />
            <StatTile label={t("home.practice.success")} value={percent(total.success)} suffix=" %" />
            <StatTile label={t("statistics.firstTry")} value={percent(total.firstTry ?? 0)} suffix=" %" />
          </div>
        )}
      </section>

      <div className={styles.homeLinks}>
        <Button variant="ghost" icon={<BookOpen />} onClick={() => navigate("/glossaire")}>{t("shell.glossary")}</Button>
        <Button variant="ghost" icon={<ChartNoAxesColumn />} onClick={() => navigate("/statistiques")}>{t("shell.statistics")}</Button>
        <Button variant="ghost" icon={<Settings />} onClick={() => navigate("/reglages")}>{t("shell.settings")}</Button>
      </div>
    </div>
  );
}

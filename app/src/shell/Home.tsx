import { ArrowRight, BookOpen, ChartNoAxesColumn, Settings } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "../components/Button";
import { StatTile } from "../components/Feedback";
import { Card } from "../components/Surface";
import { findPage, moduleTitleKey, pagesOf, pageTitleKey, visibleModules } from "../curriculum/registry";
import { t } from "../i18n";
import { Logo } from "../components/Logo";
import { useStore } from "../state/store";
import { MODULE_ICON } from "./icons";
import styles from "./Shell.module.css";

function pageFromPath(path: string) {
  const [, , module, id] = path.split("/");
  return findPage(module, id);
}

export function Home() {
  const recents = useStore((s) => s.recents);
  const lastPage = useStore((s) => s.lastPage);
  const navigate = useNavigate();
  const resume = recents[0] ? pageFromPath(recents[0]) : undefined;

  return (
    <div className={styles.column}>
      <h1 className={styles.homeBrand}>
        <Logo size={56} />
        {t("app.name")}
      </h1>

      <Card className={styles.resume} data-module={resume?.module}>
        <div>
          <p className={styles.resumeTitle}>{resume ? t(pageTitleKey(resume)) : t("home.resume.empty")}</p>
          {resume && <p className={styles.muted}>{t(moduleTitleKey(resume.module))}</p>}
        </div>
        {resume && (
          <Button size="l" icon={<ArrowRight />} onClick={() => navigate(recents[0]!)}>
            {t("home.resume")}
          </Button>
        )}
      </Card>

      <h2 className={styles.homeHeading}>{t("home.modules")}</h2>
      <div className={styles.moduleGrid}>
        {visibleModules.map((module) => {
          const Icon = MODULE_ICON[module.icon];
          const pages = pagesOf(module.id);
          const target = `/m/${module.id}/${lastPage[module.id] ?? pages[0]?.id}`;
          return (
            <Link key={module.id} to={target} data-module={module.id} data-testid="module-card" className={styles.moduleCard}>
              <span className={styles.moduleTile}><Icon aria-hidden /></span>
              <span className={styles.moduleName}>{t(moduleTitleKey(module.id))}</span>
              <span className={styles.muted}>{t(`${moduleTitleKey(module.id)}.summary`)}</span>
              <span className={styles.moduleCount}>{t("home.pages", { count: pages.length })}</span>
            </Link>
          );
        })}
      </div>

      <div className={styles.homeSplit}>
        <section>
          <h2 className={styles.homeHeading}>{t("home.recents")}</h2>
          <Card padded={false}>
            {recents.length === 0 ? (
              <p className={styles.cardEmpty}>{t("shell.recents.empty")}</p>
            ) : (
              recents.map((path) => {
                const page = pageFromPath(path);
                if (!page) return null;
                return (
                  <Link key={path} to={path} data-module={page.module} className={styles.recentRow}>
                    <span className={styles.dot} />
                    <span>{t(pageTitleKey(page))}</span>
                    <span className={styles.muted}>{t(moduleTitleKey(page.module))}</span>
                  </Link>
                );
              })
            )}
          </Card>
        </section>
        <section>
          <h2 className={styles.homeHeading}>{t("home.practice")}</h2>
          <div className={styles.tiles}>
            <StatTile label={t("home.practice.attempts")} value={0} />
            <StatTile label={t("home.practice.success")} value={0} suffix=" %" />
          </div>
          <p className={styles.muted}>{t("home.practice.empty")}</p>
        </section>
      </div>

      <div className={styles.homeLinks}>
        <Button variant="ghost" icon={<BookOpen />} onClick={() => navigate("/glossaire")}>{t("shell.glossary")}</Button>
        <Button variant="ghost" icon={<ChartNoAxesColumn />} onClick={() => navigate("/statistiques")}>{t("shell.statistics")}</Button>
        <Button variant="ghost" icon={<Settings />} onClick={() => navigate("/reglages")}>{t("shell.settings")}</Button>
      </div>
    </div>
  );
}

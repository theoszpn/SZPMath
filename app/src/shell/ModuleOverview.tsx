// Every page of a module with what it does, for a student who does not know the pages by name.
import { Link, Navigate, useParams } from "react-router-dom";
import { Card, Tag } from "../components/Surface";
import { moduleTitleKey, pagePath, pagePurposeKey, pagesOf, pageTitleKey, type ModuleId } from "../curriculum/registry";
import { t } from "../i18n";
import styles from "./Shell.module.css";

export function ModuleOverview() {
  const module = useParams()["module"] as ModuleId;
  const pages = pagesOf(module);
  if (pages.length === 0) return <Navigate to="/" replace />;
  return (
    <div className={styles.column} data-module={module} data-testid="module-overview">
      <h1 className={styles.pageTitle}>{t(moduleTitleKey(module))}</h1>
      <Card padded={false}>
        {pages.map((page) => (
          <Link key={page.id} to={pagePath(page)} className={styles.overviewRow}>
            <span className={styles.overviewTitle}>
              {t(pageTitleKey(page))}
              {page.labels?.map((label) => <Tag key={label} tone="note">{t(`label.${label}`)}</Tag>)}
            </span>
            <span className={styles.muted}>{t(pagePurposeKey(page))}</span>
          </Link>
        ))}
      </Card>
    </div>
  );
}

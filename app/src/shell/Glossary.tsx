// The glossary page (SPEC §8.4): every key word of every explanation, searchable and filtered by
// module. The entry shown is the same view the inspector uses, so links between entries work
// alike; below it, the pages that use the term. The entry is in the address (`/glossaire/<id>`),
// so the search and the statistics can link to one.
import { Search } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { cx } from "../components/cx";
import { EmptyState } from "../components/Feedback";
import { Select, TextField } from "../components/Field";
import { Card, Tag } from "../components/Surface";
import { concept, glossary, pagesUsing } from "../content/glossary";
import { moduleTitleKey, pagePath, pageTitleKey, visibleModules, type ModuleId } from "../curriculum/registry";
import { t } from "../i18n";
import { useStore } from "../state/store";
import { TraceContext } from "../trace/context";
import { ConceptView } from "../trace/InspectorHost";
import { fold } from "./search";
import styles from "./Shell.module.css";

type Filter = ModuleId | "all";
const FILTERS: { value: Filter; label: string }[] = [{ value: "all", label: t("glossary.module.all") }, ...visibleModules.map((m) => ({ value: m.id as Filter, label: t(moduleTitleKey(m.id)) }))];

export function Glossary() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [module, setModule] = useState<Filter>("all");
  const entries = useMemo(() => {
    const wanted = fold(query.trim());
    return glossary.filter((entry) => (module === "all" || entry.module === module) && (!wanted || fold(`${entry.term} ${entry.short}`).includes(wanted)));
  }, [query, module]);
  // With no entry in the address, the first of the list is shown.
  const selected = id && concept(id) ? id : glossary[0]?.id;
  const entry = selected ? concept(selected) : undefined;
  const select = (next: string) => navigate(`/glossaire/${next}`, { replace: true });
  const display = useStore((s) => s.systemDisplay);
  const pages = selected ? pagesUsing(selected) : [];

  // An entry opened from a link, the search or the statistics may be hidden by the filters: clear them.
  const listed = entries.some((item) => item.id === selected);
  useEffect(() => {
    if (id && !listed) {
      setQuery("");
      setModule("all");
    }
    // Only when the address changes: typing a query never changes the entry shown.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  // An entry reached from elsewhere is brought into view in the list.
  const current = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    // Braces matter: scrollIntoView may return a promise, which React would take for a cleanup.
    current.current?.scrollIntoView({ block: "nearest" });
  }, [selected]);

  return (
    <div className={styles.column}>
      <h1 className={styles.pageTitle}>{t("glossary.title")}</h1>
      <div className={styles.glossary}>
        <div className={styles.glossaryList}>
          <TextField value={query} onChange={setQuery} prefix={<Search />} placeholder={t("glossary.search")} aria-label={t("glossary.search")} />
          <Select<Filter> label={t("glossary.module")} value={module} options={FILTERS} onChange={setModule} />
          <p className={styles.glossaryNone} data-testid="glossary-count">{entries.length === 0 ? t("glossary.none") : t("glossary.count", { count: entries.length })}</p>
          <ul className={styles.terms} data-scroll>
            {entries.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  ref={item.id === selected ? current : undefined}
                  className={cx(styles.term, item.id === selected && styles.termOn)}
                  aria-current={item.id === selected || undefined}
                  onClick={() => select(item.id)}
                >
                  {item.term}
                </button>
              </li>
            ))}
          </ul>
        </div>
        <Card className={styles.glossaryEntry}>
          {entry ? (
            <>
              <div className={styles.glossaryHead}>
                <h2 className={styles.glossaryTerm}>{entry.term}</h2>
                <Tag>{t(`module.${entry.module}`)}</Tag>
              </div>
              {/* Links inside an entry lead to other entries. */}
              <TraceContext.Provider value={{ trace: undefined, display, compact: true, onConcept: select }}>
                <ConceptView id={entry.id} onConcept={select} />
              </TraceContext.Provider>
              {pages.length > 0 && (
                <div className={styles.glossaryPages} data-testid="glossary-pages">
                  <h3 className={styles.eyebrow}>{t("glossary.pages")}</h3>
                  <div className={styles.chips}>
                    {pages.map((page) => (
                      <Link key={page.id} to={pagePath(page)} data-module={page.module} className={styles.chip}>
                        <span className={styles.dot} />
                        {t(pageTitleKey(page))}
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <EmptyState title={t("glossary.pick")} />
          )}
        </Card>
      </div>
    </div>
  );
}

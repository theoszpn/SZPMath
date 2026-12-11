// The glossary page (SPEC §8.4): every key word of every explanation, searchable.
// The entry shown is the same view the inspector uses, so links between entries work alike.
import { Search } from "lucide-react";
import { useMemo, useState } from "react";
import { cx } from "../components/cx";
import { EmptyState } from "../components/Feedback";
import { TextField } from "../components/Field";
import { Card, Tag } from "../components/Surface";
import { concept, glossary } from "../content/glossary";
import { t } from "../i18n";
import { useStore } from "../state/store";
import { TraceContext } from "../trace/context";
import { ConceptView } from "../trace/InspectorHost";
import styles from "./Shell.module.css";

const fold = (text: string) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

export function Glossary() {
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<string | undefined>(glossary[0]?.id);
  const entries = useMemo(() => {
    const wanted = fold(query.trim());
    return wanted ? glossary.filter((entry) => fold(`${entry.term} ${entry.short}`).includes(wanted)) : glossary;
  }, [query]);
  const entry = selected ? concept(selected) : undefined;
  const display = useStore((s) => s.systemDisplay);

  return (
    <div className={styles.column}>
      <h1 className={styles.pageTitle}>{t("glossary.title")}</h1>
      <div className={styles.glossary}>
        <div className={styles.glossaryList}>
          <TextField value={query} onChange={setQuery} prefix={<Search />} placeholder={t("glossary.search")} aria-label={t("glossary.search")} />
          {entries.length === 0 && <p className={styles.glossaryNone}>{t("glossary.none")}</p>}
          <ul className={styles.terms}>
            {entries.map((item) => (
              <li key={item.id}>
                <button type="button" className={cx(styles.term, item.id === selected && styles.termOn)} aria-current={item.id === selected || undefined} onClick={() => setSelected(item.id)}>
                  {item.term}
                </button>
              </li>
            ))}
          </ul>
        </div>
        <Card className={styles.glossaryEntry} data-module={entry?.module}>
          {entry ? (
            <>
              <div className={styles.glossaryHead}>
                <h2 className={styles.glossaryTerm}>{entry.term}</h2>
                <Tag tone="accent">{t(`module.${entry.module}`)}</Tag>
              </div>
              {/* Links inside an entry lead to other entries. */}
              <TraceContext.Provider value={{ trace: undefined, display, compact: true, onConcept: setSelected }}>
                <ConceptView id={entry.id} onConcept={setSelected} />
              </TraceContext.Provider>
            </>
          ) : (
            <EmptyState title={t("glossary.pick")} />
          )}
        </Card>
      </div>
    </div>
  );
}

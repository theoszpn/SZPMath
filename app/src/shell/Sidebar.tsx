import { BookOpen, ChartNoAxesColumn, Clock, House, PanelLeftClose, PanelLeftOpen, Search, Settings, Star } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { IconButton } from "../components/Button";
import { cx } from "../components/cx";
import { Kbd } from "../components/Feedback";
import { Logo } from "../components/Logo";
import { Popover } from "../components/Surface";
import { findPage, moduleTitleKey, pagesOf, pageTitleKey, visibleModules, type ModuleId } from "../curriculum/registry";
import { t } from "../i18n";
import { useStore } from "../state/store";
import { MODULE_ICON } from "./icons";
import { search, type SearchResult } from "./search";
import styles from "./Shell.module.css";

function Item(props: { to: string; icon: ReactNode; children: ReactNode; module?: ModuleId; end?: boolean; active?: boolean }) {
  return (
    <NavLink
      to={props.to}
      end={props.end}
      data-module={props.module}
      title={typeof props.children === "string" ? props.children : undefined}
      className={({ isActive }) => cx(styles.item, (props.active ?? isActive) && styles.itemActive)}
    >
      <span className={styles.itemIcon}>{props.icon}</span>
      <span className={styles.itemLabel}>{props.children}</span>
    </NavLink>
  );
}

function pageFromPath(path: string) {
  const [, , module, id] = path.split("/");
  return findPage(module, id);
}

function PageItems(props: { paths: string[]; icon: ReactNode; empty: string }) {
  const pages = props.paths.map((path) => ({ path, page: pageFromPath(path) })).filter((x) => x.page);
  if (pages.length === 0) return <p className={styles.sectionEmpty}>{props.empty}</p>;
  return (
    <>
      {pages.map(({ path, page }) => (
        <Item key={path} to={path} icon={props.icon} module={page!.module}>
          {t(pageTitleKey(page!))}
        </Item>
      ))}
    </>
  );
}

export function SearchBox(props: { onUnfold: () => void; folded: boolean }) {
  const [query, setQuery] = useState("");
  const [cursor, setCursor] = useState(0);
  const [focused, setFocused] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const box = useRef<HTMLLabelElement>(null);
  const navigate = useNavigate();
  const results = search(query);

  useEffect(() => {
    const focus = () => {
      props.onUnfold();
      input.current?.focus();
      // When the sidebar was folded the field does not exist yet: focus it once it is rendered.
      requestAnimationFrame(() => input.current?.focus());
    };
    window.addEventListener("szp:search", focus);
    return () => window.removeEventListener("szp:search", focus);
  }, [props]);

  const open = (result: SearchResult | undefined) => {
    if (!result) return;
    navigate(result.path);
    setQuery("");
    input.current?.blur();
  };

  if (props.folded) {
    return (
      <IconButton label={t("shell.search.placeholder")} onClick={() => window.dispatchEvent(new Event("szp:search"))}>
        <Search />
      </IconButton>
    );
  }
  return (
    <>
      <label ref={box} className={styles.search}>
        <Search aria-hidden />
        <input
          ref={input}
          value={query}
          placeholder={t("shell.search.placeholder")}
          aria-label={t("shell.search.placeholder")}
          spellCheck={false}
          onChange={(event) => { setQuery(event.target.value); setCursor(0); }}
          onFocus={() => setFocused(true)}
          onBlur={() => setTimeout(() => setFocused(false), 120)}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown") setCursor((c) => Math.min(c + 1, results.length - 1));
            else if (event.key === "ArrowUp") setCursor((c) => Math.max(c - 1, 0));
            else if (event.key === "Enter") open(results[cursor]);
            else if (event.key === "Escape") { setQuery(""); input.current?.blur(); event.stopPropagation(); }
            else return;
            event.preventDefault();
          }}
        />
        {!query && <Kbd>{t("shell.search.shortcut")}</Kbd>}
      </label>
      <Popover open={focused && query.trim() !== ""} onClose={() => setQuery("")} anchor={box.current} label={t("shell.search.placeholder")} className={styles.results}>
        {results.length === 0 ? (
          <p className={styles.sectionEmpty}>{t("shell.search.empty", { query })}</p>
        ) : (
          results.map((result, i) => {
            const Icon = result.kind === "module" ? MODULE_ICON[visibleModules.find((m) => m.id === result.module)!.icon] : undefined;
            return (
              <button key={result.path} type="button" data-module={result.module} className={cx(styles.result, i === cursor && styles.resultActive)} onMouseEnter={() => setCursor(i)} onMouseDown={(event) => { event.preventDefault(); open(result); }}>
                <span className={styles.dot}>{Icon && <Icon aria-hidden />}</span>
                <span className={styles.resultTitle}>{result.title}</span>
                <span className={styles.resultContext}>{result.context}</span>
              </button>
            );
          })
        )}
      </Popover>
    </>
  );
}

export function Sidebar() {
  const open = useStore((s) => s.sidebarOpen);
  const toggle = useStore((s) => s.toggleSidebar);
  const set = useStore((s) => s.set);
  const favourites = useStore((s) => s.favourites);
  const recents = useStore((s) => s.recents);
  const lastPage = useStore((s) => s.lastPage);
  const location = useLocation();
  const currentModule = location.pathname.startsWith("/m/") ? location.pathname.split("/")[2] : undefined;

  return (
    <nav className={styles.sidebar} data-print="hide" data-open={open || undefined} data-accent="brand" aria-label={t("shell.menu")}>
      <div className={styles.brandRow}>
        <Logo size={28} />
        <span className={styles.brandName}>{t("app.name")}</span>
        <IconButton size="s" label={t(open ? "shell.sidebar.fold" : "shell.sidebar.unfold")} onClick={toggle} className={styles.foldButton}>
          {open ? <PanelLeftClose /> : <PanelLeftOpen />}
        </IconButton>
      </div>

      <Item to="/" end icon={<span className={styles.menuIcon}><House aria-hidden /></span>}>
        {t("shell.menu")}
      </Item>
      <SearchBox folded={!open} onUnfold={() => set({ sidebarOpen: true })} />

      <div className={styles.scroll}>
        {open && (
          <>
            <h2 className={styles.sectionTitle}>{t("shell.favourites")}</h2>
            <PageItems paths={favourites} icon={<Star aria-hidden />} empty={t("shell.favourites.empty")} />
            <h2 className={styles.sectionTitle}>{t("shell.recents")}</h2>
            <PageItems paths={recents} icon={<Clock aria-hidden />} empty={t("shell.recents.empty")} />
          </>
        )}
        <h2 className={styles.sectionTitle}>{t("shell.modules")}</h2>
        {visibleModules.map((module) => {
          const Icon = MODULE_ICON[module.icon];
          const page = lastPage[module.id] ?? pagesOf(module.id)[0]?.id;
          return (
            <Item key={module.id} to={`/m/${module.id}/${page}`} module={module.id} active={currentModule === module.id} icon={<span className={styles.moduleIcon}><Icon aria-hidden /></span>}>
              {t(moduleTitleKey(module.id))}
            </Item>
          );
        })}
      </div>

      <div className={styles.bottom}>
        <Item to="/glossaire" icon={<BookOpen aria-hidden />}>{t("shell.glossary")}</Item>
        <Item to="/statistiques" icon={<ChartNoAxesColumn aria-hidden />}>{t("shell.statistics")}</Item>
        <Item to="/reglages" icon={<Settings aria-hidden />}>{t("shell.settings")}</Item>
      </div>
    </nav>
  );
}

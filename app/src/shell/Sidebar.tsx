import { BookOpen, ChartNoAxesColumn, Clock, House, PanelLeftClose, PanelLeftOpen, Search, Settings, SquareFunction, Star } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { IconButton } from "../components/Button";
import { cx } from "../components/cx";
import { Kbd } from "../components/Feedback";
import { modifierName } from "../platform/keys";
import { Logo } from "../components/Logo";
import { Popover } from "../components/Surface";
import { findPage, moduleTitleKey, pagesOf, pageTitleKey, visibleModules, type ModuleId } from "../curriculum/registry";
import { t } from "../i18n";
import { useStore } from "../state/store";
import { MODULE_ICON } from "./icons";
import { search, type SearchKind, type SearchResult } from "./search";
import styles from "./Shell.module.css";

function Item(props: { to: string; icon: ReactNode; children: ReactNode; module?: ModuleId; end?: boolean; active?: boolean; tour?: string }) {
  return (
    <NavLink
      to={props.to}
      end={props.end}
      data-module={props.module}
      data-tour={props.tour}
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

const KIND_HEADING: Record<SearchKind, string> = { page: "shell.search.pages", module: "shell.search.modules", term: "shell.search.terms", formula: "shell.search.formulas" };

function ResultIcon({ result }: { result: SearchResult }) {
  if (result.kind === "module") {
    const Icon = MODULE_ICON[visibleModules.find((m) => m.id === result.module)!.icon];
    return <Icon aria-hidden />;
  }
  if (result.kind === "term") return <BookOpen aria-hidden />;
  if (result.kind === "formula") return <SquareFunction aria-hidden />;
  return null;
}

export function SearchBox(props: { onUnfold: () => void; folded: boolean }) {
  const [query, setQuery] = useState("");
  const [cursor, setCursor] = useState(0);
  const [focused, setFocused] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const box = useRef<HTMLLabelElement>(null);
  const active = useRef<HTMLButtonElement>(null);
  // The results stay a moment after the field loses focus, so that a click on one lands; focusing again cancels that.
  const blurTimer = useRef<number | undefined>(undefined);
  const navigate = useNavigate();
  const groups = useMemo(() => search(query), [query]);
  // The arrows walk through every result, whatever its group.
  const results = groups.flatMap((group) => group.results);
  const shown = focused && query.trim() !== "";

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

  useEffect(() => {
    active.current?.scrollIntoView({ block: "nearest" });
  }, [cursor]);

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
      <label ref={box} className={styles.search} data-tour="search">
        <Search aria-hidden />
        <input
          ref={input}
          value={query}
          role="combobox"
          aria-expanded={shown}
          aria-controls="search-results"
          aria-activedescendant={shown && results[cursor] ? `search-result-${cursor}` : undefined}
          aria-autocomplete="list"
          placeholder={t("shell.search.placeholder")}
          aria-label={t("shell.search.placeholder")}
          spellCheck={false}
          onChange={(event) => { setQuery(event.target.value); setCursor(0); }}
          onFocus={() => { window.clearTimeout(blurTimer.current); setFocused(true); }}
          onBlur={() => { blurTimer.current = window.setTimeout(() => setFocused(false), 120); }}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown") setCursor((c) => Math.min(c + 1, results.length - 1));
            else if (event.key === "ArrowUp") setCursor((c) => Math.max(c - 1, 0));
            else if (event.key === "Enter") open(results[cursor]);
            else if (event.key === "Escape") { setQuery(""); input.current?.blur(); event.stopPropagation(); }
            else return;
            event.preventDefault();
          }}
        />
        {!query && <Kbd>{t("shell.search.shortcut", { mod: modifierName() })}</Kbd>}
      </label>
      <Popover open={shown} onClose={() => setQuery("")} anchor={box.current} label={t("shell.search.placeholder")} className={styles.results}>
        {results.length === 0 ? (
          <p className={styles.sectionEmpty}>{t("shell.search.empty", { query })}</p>
        ) : (
          <div id="search-results" role="listbox" aria-label={t("shell.search.results")}>
            {groups.map((group) => (
              <div key={group.kind} role="group" aria-labelledby={`search-group-${group.kind}`} data-testid={`search-group-${group.kind}`}>
                <h3 id={`search-group-${group.kind}`} className={styles.resultGroup}>{t(KIND_HEADING[group.kind])}</h3>
                {group.results.map((result) => {
                  const i = results.indexOf(result);
                  return (
                    <button
                      key={result.path}
                      id={`search-result-${i}`}
                      ref={i === cursor ? active : undefined}
                      type="button"
                      role="option"
                      aria-selected={i === cursor}
                      tabIndex={-1}
                      data-module={result.module}
                      className={cx(styles.result, i === cursor && styles.resultActive)}
                      onMouseEnter={() => setCursor(i)}
                      onMouseDown={(event) => { event.preventDefault(); open(result); }}
                    >
                      <span className={styles.dot}><ResultIcon result={result} /></span>
                      <span className={styles.resultTitle}>{result.title}</span>
                      <span className={styles.resultContext}>{result.context}</span>
                      {result.hint && <span className={styles.resultHint}>{result.hint}</span>}
                    </button>
                  );
                })}
              </div>
            ))}
          </div>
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
        {t("shell.home")}
      </Item>
      <SearchBox folded={!open} onUnfold={() => set({ sidebarOpen: true })} />

      <div className={styles.scroll} data-scroll>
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
        <Item to="/reglages" tour="settings" icon={<Settings aria-hidden />}>{t("shell.settings")}</Item>
      </div>
    </nav>
  );
}

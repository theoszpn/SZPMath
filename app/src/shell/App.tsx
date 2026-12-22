// The application shell: sidebar, top bar, content area, global shortcuts (SPEC §9.1, §9.7).
import { Suspense, useEffect, useState } from "react";
import { HashRouter, Navigate, Route, Routes, useLocation, useNavigate, useParams } from "react-router-dom";
import { Button } from "../components/Button";
import { closeTopOverlay } from "../components/overlay";
import { Dialog } from "../components/Surface";
import { findPage, pagePath, pagesOf, type ModuleId } from "../curriculum/registry";
import { engine } from "../engine/client";
import { Gallery } from "../gallery/Gallery";
import { t } from "../i18n";
import { PAGE_COMPONENTS } from "../pages";
import { checkForUpdate } from "../platform/update";
import { resolveTheme, useStore } from "../state/store";
import { Home } from "./Home";
import { BuildingPage } from "./PageScaffold";
import { PillBar } from "./PillBar";
import { Glossary } from "./Glossary";
import { Settings } from "./Settings";
import { Statistics } from "./Statistics";
import { Sidebar } from "./Sidebar";
import styles from "./Shell.module.css";

function ModulePage() {
  const { module, page: pageId } = useParams();
  const visit = useStore((s) => s.visit);
  const lastPage = useStore((s) => s.lastPage);
  const page = findPage(module, pageId);
  useEffect(() => {
    if (page) visit(page.module, page.id, pagePath(page));
  }, [page, visit]);
  if (!page) {
    const pages = pagesOf(module as ModuleId);
    const target = pages.find((p) => p.id === lastPage[module ?? ""]) ?? pages[0];
    return <Navigate to={target ? pagePath(target) : "/"} replace />;
  }
  const Built = PAGE_COMPONENTS[`${page.module}/${page.id}`];
  return (
    <div className={styles.moduleFrame} data-print="flow">
      {/* The module's colour stops at the top bar: page content looks the same in every module. */}
      <div className={styles.topbar} data-print="hide" data-module={page.module}>
        <PillBar pages={pagesOf(page.module)} current={page} />
      </div>
      <div className={styles.content} data-print="flow" data-accent="brand" key={page.id}>
        {Built ? (
          <Suspense fallback={null}>
            <Built page={page} />
          </Suspense>
        ) : (
          <BuildingPage page={page} />
        )}
      </div>
    </div>
  );
}

function Plain(props: { children: React.ReactNode }) {
  return <div className={styles.plain} data-scroll>{props.children}</div>;
}

/** Every element Tab stops on, in document order. */
function tabStops(): HTMLElement[] {
  const scope = document.querySelector<HTMLElement>('[aria-modal="true"]') ?? document.body;
  return [...scope.querySelectorAll<HTMLElement>("a[href], button, input, select, textarea, [tabindex]")].filter(
    (element) => element.tabIndex >= 0 && !(element as HTMLButtonElement).disabled && element.getClientRects().length > 0 && getComputedStyle(element).visibility !== "hidden",
  );
}

/**
 * A page that opens with nothing focused gives the keyboard to its first text field, when one is
 * in view: the student types at once, and Tab moves on from there instead of folding the sidebar.
 */
function FocusOnOpen() {
  const { pathname } = useLocation();
  useEffect(() => {
    let tries = 0;
    let frame = 0;
    const attempt = () => {
      if (document.activeElement !== document.body && document.activeElement !== null) return;
      const field = document.querySelector<HTMLElement>('main input:not([type="checkbox"]):not([type="radio"]):not([type="range"]):not([disabled]), main textarea:not([disabled])');
      const rect = field?.getBoundingClientRect();
      if (field && rect && rect.top >= 0 && rect.bottom <= window.innerHeight) field.focus({ preventScroll: true });
      else if (++tries < 40) frame = requestAnimationFrame(attempt);
    };
    frame = requestAnimationFrame(attempt);
    return () => cancelAnimationFrame(frame);
  }, [pathname]);
  return null;
}

function Shortcuts() {
  const navigate = useNavigate();
  const location = useLocation();
  const toggleSidebar = useStore((s) => s.toggleSidebar);
  const toggleFavourite = useStore((s) => s.toggleFavourite);
  const [asking, setAsking] = useState(false);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      const mod = event.ctrlKey || event.metaKey;
      const key = event.key.toLowerCase();
      if (event.key === "Escape") {
        if (closeTopOverlay()) return;
        if (location.pathname !== "/") setAsking(true);
      } else if (event.key === "Tab" && !mod && !event.altKey) {
        const active = document.activeElement;
        if (active === document.body || active === null) {
          // Tab folds the sidebar only when no element has focus; Shift+Tab still enters the page from its end.
          if (event.shiftKey) return;
          event.preventDefault();
          toggleSidebar();
        } else {
          // Tabbing past the last control comes back to the first one: focus never falls back on the
          // page itself, where the next Tab would fold the sidebar instead of moving on.
          const stops = tabStops();
          const edge = event.shiftKey ? stops[0] : stops[stops.length - 1];
          if (active === edge && stops.length > 1) {
            event.preventDefault();
            (event.shiftKey ? stops[stops.length - 1] : stops[0])?.focus();
          }
        }
      } else if (mod && key === "b") {
        event.preventDefault();
        toggleSidebar();
      } else if (mod && key === "k") {
        event.preventDefault();
        window.dispatchEvent(new Event("szp:search"));
      } else if (mod && key === "d" && location.pathname.startsWith("/m/")) {
        event.preventDefault();
        toggleFavourite(location.pathname);
      } else if (mod && event.key === "Enter") {
        window.dispatchEvent(new Event("szp:run"));
      } else if (event.altKey && event.key === "ArrowLeft") navigate(-1);
      else if (event.altKey && event.key === "ArrowRight") navigate(1);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [navigate, location.pathname, toggleSidebar, toggleFavourite]);

  return (
    <Dialog
      open={asking}
      onClose={() => setAsking(false)}
      title={t("shell.backToMenu.title")}
      actions={
        <>
          <Button onClick={() => setAsking(false)}>{t("shell.cancel")}</Button>
          <Button variant="primary" data-autofocus onClick={() => { setAsking(false); navigate("/"); }}>{t("shell.backToMenu.confirm")}</Button>
        </>
      }
    >
      {t("shell.backToMenu.body")}
    </Dialog>
  );
}

export function App() {
  const theme = useStore((s) => s.theme);
  const sidebarOpen = useStore((s) => s.sidebarOpen);

  useEffect(() => {
    const apply = () => { document.documentElement.dataset["theme"] = resolveTheme(theme); };
    apply();
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, [theme]);

  // The engine warms up in the background; the shell never waits for it.
  // Its state is mirrored on <html> so that styles and tests can see it.
  useEffect(() => {
    const mirror = () => {
      const state = engine.getState();
      document.documentElement.dataset["engine"] = state.status;
      if (state.status === "ready") document.documentElement.dataset["engineReadyMs"] = String(state.timings.readyMs);
      if (state.status === "failed") document.documentElement.dataset["engineDetail"] = state.detail;
    };
    mirror();
    const unsubscribe = engine.subscribe(mirror);
    engine.start();
    return unsubscribe;
  }, []);

  // The one request the app may make (SPEC §8.11): asked once the window is up, never awaited.
  const updateCheck = useStore((s) => s.updateCheck);
  useEffect(() => void checkForUpdate(), [updateCheck]);

  return (
    <HashRouter>
      <div className={styles.app} data-print="flow" data-sidebar={sidebarOpen ? "open" : "rail"}>
        <Sidebar />
        <main className={styles.main} data-print="flow">
          <Routes>
            <Route path="/" element={<Plain><Home /></Plain>} />
            <Route path="/m/:module" element={<ModulePage />} />
            <Route path="/m/:module/:page" element={<ModulePage />} />
            <Route path="/glossaire" element={<Plain><Glossary /></Plain>} />
            <Route path="/glossaire/:id" element={<Plain><Glossary /></Plain>} />
            <Route path="/statistiques" element={<Plain><Statistics /></Plain>} />
            <Route path="/reglages" element={<Plain><Settings /></Plain>} />
            <Route path="/galerie" element={<Plain><Gallery /></Plain>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
        <Shortcuts />
        <FocusOnOpen />
      </div>
    </HashRouter>
  );
}

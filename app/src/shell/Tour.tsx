// The guided tour (SPEC §8.12). The welcome of the first launch leads into it, and Réglages replays
// it. It is given on a real page with a built-in example solved, and points at real elements one at
// a time. It only reads the page through `data-tour` anchors and test ids, and drives it as a
// student would: a click on a value, the page's own events. No page knows about it. When it ends,
// the student is back where they were, and nothing of theirs has changed.
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { create } from "zustand";
import examples from "../../content/fr/examples/pivot-gauss.json";
import { Button } from "../components/Button";
import { closeTopOverlay, hasOpenOverlay } from "../components/overlay";
import { t } from "../i18n";
import { modifierName } from "../platform/keys";
import { useStore } from "../state/store";
import type { PageMode } from "./PageScaffold";
import { holesPath, placeBubble, type Box } from "./tourPlacement";
import styles from "./Tour.module.css";

/** The page the tour is given on, and the example it solves there. */
const PAGE = "/m/algebre/pivot-gauss";
const SOLVER = "pivot-gauss";
const EXAMPLE = examples[0]!;

interface TourStep {
  id: string;
  /** What the step points at: the first visible match. */
  target: string;
  /** Something else the step shows, highlighted too. */
  also?: string;
  /** The step clicks its target, as a student would: the inspector opens. */
  open?: boolean;
  mode?: PageMode;
}

const INSPECTOR = '[data-tour="inspector"]';
const STEPS: TourStep[] = [
  { id: "value", target: '[data-testid="explanation"] button[data-v]', open: true, also: INSPECTOR },
  { id: "concept", target: '[data-testid="explanation"] [data-concept]', open: true, also: INSPECTOR },
  { id: "practice", target: '[data-tour="mode"]', also: '[data-testid="practice"] [data-question]', mode: "practice" },
  { id: "examples", target: '[data-tour="examples"]' },
  { id: "history", target: '[data-tour="history"]' },
  { id: "formulas", target: '[data-tour="formulas"]' },
  { id: "export", target: '[data-tour="export"]' },
  { id: "search", target: '[data-tour="search"]' },
  { id: "settings", target: '[data-tour="settings"]' },
];

/** Room left around a highlighted element, between it and the bubble, and between the bubble and the window. */
const PAD = 5;
const GAP = 12;
const MARGIN = 12;
/** How long a step waits for its element before it is shown without one (in frames). */
const PATIENCE = 180;
/** How many values or words a step tries before it keeps one the inspector covers. */
const TRIES = 8;
/** Marks the value or the word a step opened: the one it highlights. */
const CHOSEN = "data-tour-chosen";

type Phase = "off" | "running";
const useTour = create<{ phase: Phase; step: number }>(() => ({ phase: "off", step: 0 }));
/** What had the keyboard before the tour: it gets it back at the end, when it is still there. */
let returnFocus: Element | null = null;

/** What the tour changes to show its example, as it was before: put back when the tour ends. */
interface Before {
  path: string;
  input: unknown;
  recents: string[];
  lastPage: Record<string, string>;
  sidebarOpen: boolean;
}
let before: Before | null = null;

/** Starts the tour (the end of the welcome, Réglages). `from` is what gets the keyboard back: the button pressed, or what had it before the welcome. */
export function startTour(from?: Element | null): void {
  returnFocus = from instanceof Element ? from : document.activeElement;
  useTour.setState({ phase: "running", step: 0 });
}

/** The page the student was on, and what they had there, come back. */
function restore(navigate: (path: string) => void): void {
  const was = before;
  before = null;
  if (!was || was.path === PAGE) return;
  navigate(was.path);
  // Once the page of the example is gone (it may still write its input while it leaves), and the
  // page that comes back has counted as a visit: what was typed and the lists are put back.
  requestAnimationFrame(() => {
    const { [SOLVER]: _example, ...others } = useStore.getState().pages;
    useStore.getState().set({ pages: was.input === undefined ? others : { ...others, [SOLVER]: was.input }, recents: was.recents, lastPage: was.lastPage, sidebarOpen: was.sidebarOpen });
  });
}

function frame(): Promise<void> {
  return new Promise((resolve) => {
    requestAnimationFrame(() => resolve());
  });
}
const visible = (selector: string): HTMLElement | null => [...document.querySelectorAll<HTMLElement>(selector)].find((element) => element.getClientRects().length > 0) ?? null;
const covers = (panel: HTMLElement, element: HTMLElement): boolean => {
  const [p, e] = [panel.getBoundingClientRect(), element.getBoundingClientRect()];
  return e.left < p.right && p.left < e.right && e.top < p.bottom && p.top < e.bottom;
};
const setMode = (mode: PageMode) => window.dispatchEvent(new CustomEvent<PageMode>("szp:mode", { detail: mode }));

/** The part of an element that is in the window, with some room around it. */
function boxOf(element: HTMLElement, view: { width: number; height: number }): Box | null {
  const rect = element.getBoundingClientRect();
  const left = Math.max(0, Math.round(rect.left) - PAD);
  const top = Math.max(0, Math.round(rect.top) - PAD);
  const right = Math.min(view.width, Math.round(rect.right) + PAD);
  const bottom = Math.min(view.height, Math.round(rect.bottom) + PAD);
  return right > left && bottom > top ? { left, top, width: right - left, height: bottom - top } : null;
}

interface Layout {
  view: { width: number; height: number };
  /** The target first, then what the step also shows. */
  boxes: Box[];
  hasTarget: boolean;
}

function Running({ onEnd }: { onEnd: () => void }) {
  const index = useTour((s) => s.step);
  /** The step whose page state is in place: the one on screen. -1 while the example is being solved. */
  const [shown, setShown] = useState(-1);
  const [ready, setReady] = useState(false);
  const [layout, setLayout] = useState<Layout>({ view: { width: window.innerWidth, height: window.innerHeight }, boxes: [], hasTarget: false });
  const [place, setPlace] = useState<{ left: number; top: number } | null>(null);
  const bubble = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const pathAtStart = useRef(pathname);
  const step = STEPS[shown];

  // Note where the student is and what the tour is about to change; put it back when the tour ends.
  const leave = useRef(navigate);
  leave.current = navigate;
  useEffect(() => {
    const store = useStore.getState();
    before = { path: pathAtStart.current, input: store.pages[SOLVER], recents: store.recents, lastPage: store.lastPage, sidebarOpen: store.sidebarOpen };
    return () => restore((path) => leave.current(path));
  }, []);

  // Open the page, give it the example and solve it as soon as the engine is ready.
  useEffect(() => {
    const store = useStore.getState();
    store.set({ sidebarOpen: true });
    store.setPage(SOLVER, EXAMPLE.input);
    navigate(PAGE);
    let asked = false;
    let request = 0;
    const wait = () => {
      const engine = document.documentElement.dataset["engine"];
      if (visible(STEPS[0]!.target)) return setReady(true);
      if (engine === "failed") return onEnd();
      if (!asked && engine === "ready" && document.querySelector('[data-testid="solve"]')) {
        asked = true;
        // The tour's example is not the student's work: it stays out of the input history.
        window.dispatchEvent(new CustomEvent("szp:run", { detail: { remember: false } }));
      }
      request = requestAnimationFrame(wait);
    };
    request = requestAnimationFrame(wait);
    return () => {
      cancelAnimationFrame(request);
      // The page is left as a student would find it: the explanation, nothing floating over it.
      setMode("explanation");
      if (hasOpenOverlay()) closeTopOverlay();
    };
  }, [navigate, onEnd]);

  // Leaving the page ends the tour.
  useEffect(() => {
    if (ready && pathname !== PAGE) onEnd();
  }, [ready, pathname, onEnd]);

  // Put the page in the state the step describes, then show the step.
  useEffect(() => {
    if (!ready) return;
    const next = STEPS[index]!;
    let live = true;
    void (async () => {
      setMode(next.mode ?? "explanation");
      for (let i = 0; i < 8 && hasOpenOverlay(); i++) {
        closeTopOverlay();
        await frame();
        await frame();
      }
      for (let i = 0; live && i < PATIENCE && !visible(next.target); i++) await frame();
      if (!live) return;
      const matches = [...document.querySelectorAll<HTMLElement>(next.target)].filter((element) => element.getClientRects().length > 0);
      if (!next.open) matches[0]?.scrollIntoView({ block: "center", inline: "nearest" });
      else {
        // A real click, as a student's: the inspector opens beside what was pressed. In a small window it
        // cannot always move off it; the step then takes the next value or word, one the inspector leaves in view.
        for (const [i, target] of matches.slice(0, TRIES).entries()) {
          target.scrollIntoView({ block: "center", inline: "nearest" });
          target.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true }));
          target.click();
          let panel: HTMLElement | null = null;
          for (let n = 0; live && n < PATIENCE && !(panel = visible(INSPECTOR)); n++) await frame();
          await frame();
          if (!live) return;
          if (!panel || !covers(panel, target) || i === Math.min(matches.length, TRIES) - 1) {
            target.setAttribute(CHOSEN, "");
            break;
          }
          closeTopOverlay();
          for (let n = 0; live && n < PATIENCE && visible(INSPECTOR); n++) await frame();
        }
      }
      if (live) setShown(index);
    })();
    return () => {
      live = false;
      document.querySelector(`[${CHOSEN}]`)?.removeAttribute(CHOSEN);
    };
  }, [ready, index]);

  // Follow the highlighted elements: the window is resized, the page scrolls, the inspector moves.
  useEffect(() => {
    let request = 0;
    const measure = () => {
      const view = { width: window.innerWidth, height: window.innerHeight };
      const elements = step ? [visible(`[${CHOSEN}]`) ?? visible(step.target), step.also ? visible(step.also) : null] : [];
      const target = elements[0] ? boxOf(elements[0], view) : null;
      const also = elements[1] ? boxOf(elements[1], view) : null;
      const next: Layout = { view, boxes: [target, also].filter((box): box is Box => box !== null), hasTarget: target !== null };
      setLayout((current) => (JSON.stringify(current) === JSON.stringify(next) ? current : next));
      request = requestAnimationFrame(measure);
    };
    measure();
    return () => cancelAnimationFrame(request);
  }, [step]);

  useLayoutEffect(() => {
    const element = bubble.current;
    if (!element) return;
    const target = layout.hasTarget ? (layout.boxes[0] ?? null) : null;
    const avoid = layout.hasTarget ? layout.boxes.slice(1) : layout.boxes;
    setPlace(placeBubble(target, avoid, { width: element.offsetWidth, height: element.offsetHeight }, layout.view, GAP, MARGIN));
  }, [layout, shown]);

  // The keyboard goes to the bubble at every step.
  useEffect(() => {
    bubble.current?.querySelector<HTMLElement>("[data-autofocus]")?.focus({ preventScroll: true });
  }, [shown]);

  const last = shown === STEPS.length - 1;
  const next = useCallback(() => {
    const { step: current } = useTour.getState();
    if (current >= STEPS.length - 1) onEnd();
    else useTour.setState({ step: current + 1 });
  }, [onEnd]);
  const previous = useCallback(() => useTour.setState((s) => ({ step: Math.max(0, s.step - 1) })), []);

  // The tour takes the keyboard before the shell: Échap leaves it, the arrows move through it,
  // and the application's shortcuts wait until it is over. Tab is left to the shell, which keeps it in the bubble.
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Tab") return;
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopImmediatePropagation();
        onEnd();
      } else if (event.ctrlKey || event.metaKey || event.altKey) event.stopImmediatePropagation();
      else if (event.key === "ArrowRight" && shown >= 0) next();
      else if (event.key === "ArrowLeft" && shown >= 0) previous();
    };
    window.addEventListener("keydown", onKeyDown, true);
    return () => window.removeEventListener("keydown", onKeyDown, true);
  }, [onEnd, next, previous, shown]);

  const id = step?.id ?? "preparing";
  const params = { mod: modifierName() };
  return (
    <div className={styles.tour} data-accent="brand" data-print="hide" data-testid="tour">
      {/* Nothing behind the tour can be pressed, and pressing there does not take the keyboard away from the bubble. */}
      <div className={styles.blocker} onMouseDown={(event) => event.preventDefault()} />
      <div className={styles.scrim} style={{ clipPath: `path(evenodd, "${holesPath(layout.view, layout.boxes)}")` }} />
      {layout.boxes.map((box, i) => (
        <span key={i} className={styles.ring} data-tour-ring={i === 0 && layout.hasTarget ? "target" : "also"} style={box} aria-hidden />
      ))}
      <div
        key={shown}
        ref={bubble}
        className={styles.bubble}
        role="dialog"
        aria-modal="true"
        aria-labelledby="tour-title"
        aria-describedby="tour-body"
        data-tour-step={id}
        style={place ?? { visibility: "hidden" }}
      >
        {step && <p className={styles.count}>{t("tour.count", { step: shown + 1, total: STEPS.length })}</p>}
        <h2 id="tour-title" className={styles.title}>
          {t(`tour.${id}.title`, params)}
        </h2>
        <p id="tour-body" className={styles.body}>
          {t(`tour.${id}.body`, params)}
        </p>
        <div className={styles.actions}>
          <Button variant="ghost" size="s" data-autofocus={step ? undefined : true} onClick={onEnd}>
            {t("tour.skip")}
          </Button>
          <span className={styles.grow} />
          {shown > 0 && <Button onClick={previous}>{t("tour.previous")}</Button>}
          {step && (
            <Button variant="primary" data-autofocus onClick={next}>
              {t(last ? "tour.finish" : "tour.next")}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}

export function Tour() {
  const phase = useTour((s) => s.phase);

  const end = useCallback(() => {
    useTour.setState({ phase: "off", step: 0 });
    // Once the page the student was on is back: the keyboard returns to what had it, found again by
    // its anchor when the page was drawn anew, or else to the page's main button.
    const from = returnFocus instanceof HTMLElement ? returnFocus : null;
    const anchor = from?.closest<HTMLElement>("[data-tour]")?.dataset["tour"];
    let tries = 0;
    const focus = () => {
      const again = anchor ? document.querySelector<HTMLElement>(`[data-tour="${anchor}"]`) : null;
      const back = from?.isConnected && from !== document.body ? from : anchor ? (again?.querySelector<HTMLElement>("button") ?? again) : document.querySelector<HTMLElement>('[data-testid="solve"]');
      // Not before the tour is off the screen and the page it left is drawn again.
      if (back && !document.querySelector('[data-testid="tour"]')) back.focus({ preventScroll: true });
      else if (++tries < 30) requestAnimationFrame(focus);
    };
    requestAnimationFrame(focus);
  }, []);

  return phase === "running" ? <Running onEnd={end} /> : null;
}

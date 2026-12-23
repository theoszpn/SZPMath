// The main renderer of a trace: the whole derivation, top to bottom (SPEC §8.1).
// It maps blocks to shared components and contains no mathematics.
import { ChevronLeft, ChevronRight } from "lucide-react";
import { createContext, Fragment, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from "react";
import { flushSync } from "react-dom";
import { Button, IconButton } from "../components/Button";
import { cx } from "../components/cx";
import { Pinned } from "../components/charts/Pinned";
import { PlaneChart } from "../components/charts/Plane";
import { Callout, DataTableDisplay, MatrixDisplay, ResultBox, RuleBox, SystemDisplay, VariationTable } from "../components/math/Display";
import { InlineMath, MathBlock, plainMath } from "../components/math/tex";
import { ValueKeys } from "../components/math/ValueKeys";
import { TreeDisplay } from "../components/math/TreeDisplay";
import { ChartView } from "../components/charts/ChartView";
import { Tag } from "../components/Surface";
import { PAGES } from "../curriculum/registry";
import type { Block, Step, TableCell, Trace } from "../engine/protocol";
import { t } from "../i18n";
import { useStore } from "../state/store";
import FadeContent from "../vendor/react-bits/FadeContent";
import { TraceContext, useTrace } from "./context";
import { RichText } from "./RichText";
import styles from "./Trace.module.css";

/** The drawings of the explanation that can be pinned beside or above it, and whether they are. */
const PinnedDrawing = createContext<{ blocks: readonly Block[]; pinned: boolean }>({ blocks: [], pinned: false });

/** From this width of the explanation on, the pinned drawing has its own column beside the text. */
const SIDE_FROM = 1000;
/** A step counts as being read once its top has passed this share of the visible height. */
const READING_LINE = 0.6;
/** For the outline, a part is being read once its top is this far down the zone, under what is pinned there. */
const PHASE_LINE = 0.25;

/** True while the page is being printed or exported: nothing is pinned then, every drawing is in its step. */
function usePrinting(): boolean {
  const [printing, setPrinting] = useState(false);
  useEffect(() => {
    const root = document.documentElement;
    const on = () => flushSync(() => setPrinting(true));
    const off = () => setPrinting(root.hasAttribute("data-exporting"));
    const observer = new MutationObserver(() => flushSync(() => setPrinting(root.hasAttribute("data-exporting"))));
    observer.observe(root, { attributes: true, attributeFilter: ["data-exporting"] });
    window.addEventListener("beforeprint", on);
    window.addEventListener("afterprint", off);
    return () => {
      observer.disconnect();
      window.removeEventListener("beforeprint", on);
      window.removeEventListener("afterprint", off);
    };
  }, []);
  return printing;
}

/** Whether the explanation is wide enough for a column of its own beside the text. */
function useSideColumn(article: RefObject<HTMLElement | null>): boolean {
  const [side, setSide] = useState(false);
  useLayoutEffect(() => {
    const element = article.current;
    if (!element) return;
    const measure = () => setSide(element.clientWidth >= SIDE_FROM);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, [article]);
  return side;
}

/** The zone that scrolls around the explanation. */
function scrollerOf(element: HTMLElement): HTMLElement | null {
  let scroller: HTMLElement | null = element.parentElement;
  while (scroller && !["auto", "scroll"].includes(getComputedStyle(scroller).overflowY)) scroller = scroller.parentElement;
  return scroller;
}

/** Among several drawings, the one of the step being read: the last whose step has been reached, else the first. */
function useReadDrawing(article: RefObject<HTMLElement | null>, stepIds: readonly string[], active: boolean): [number, (index: number) => void] {
  const [current, setCurrent] = useState(0);
  const key = stepIds.join(" ");
  useEffect(() => {
    const element = article.current;
    if (!active || !element || stepIds.length < 2) {
      setCurrent(0);
      return;
    }
    const scroller = scrollerOf(element);
    let last = -1;
    const update = () => {
      const view = scroller?.getBoundingClientRect() ?? { top: 0, height: window.innerHeight };
      const line = view.top + view.height * READING_LINE;
      const atEnd = scroller ? scroller.scrollTop > 0 && scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 2 : false;
      let index = 0;
      stepIds.forEach((id, i) => {
        const step = element.querySelector(`[data-step="${CSS.escape(id)}"]`);
        if (step && (atEnd || step.getBoundingClientRect().top <= line)) index = i;
      });
      // Only a change of what is being read moves the drawing: a choice made by hand holds until then.
      if (index !== last) setCurrent(index);
      last = index;
    };
    update();
    document.addEventListener("scroll", update, true);
    window.addEventListener("resize", update);
    return () => {
      document.removeEventListener("scroll", update, true);
      window.removeEventListener("resize", update);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [article, key, active]);
  return [Math.min(current, Math.max(0, stepIds.length - 1)), setCurrent];
}

export function BlockView({ block }: { block: Block }) {
  const { trace, display, compact, onValue, columnTones } = useTrace();
  const drawing = useContext(PinnedDrawing);
  switch (block.type) {
    case "paragraph":
      return (
        <p>
          <RichText text={block.text} />
        </p>
      );
    case "math":
      // Left-aligned, like the lines of a written solution.
      return <MathBlock latex={block.latex} align="start" onValueClick={onValue ? (id) => onValue(id) : undefined} />;
    case "callout":
      return (
        <div className={styles.measure}>
        <Callout tone={block.tone === "hors-programme" ? "remark" : block.tone}>
          {block.tone === "hors-programme" && (
            <>
              {/* On a bonus page what is off the programme is the chapter itself: it keeps the page's label. */}
              <Tag tone="note">{t(PAGES.find((page) => page.id === trace?.page)?.labels?.includes("bonus") ? "label.bonus" : "label.hors-programme")}</Tag>{" "}
            </>
          )}
          <RichText text={block.text} />
        </Callout>
        </div>
      );
    case "result":
      return (
        <div className={styles.measure}>
          <ResultBox tone={block.tone}>
            <RichText text={block.text} />
          </ResultBox>
        </div>
      );
    case "rule":
      return (
        <div className={styles.measure}>
          <RuleBox name={t(block.nameKey)} latex={block.latex} />
        </div>
      );
    case "matrices":
    {
      const shown = block.items.map((item, i) =>
            item.kind === "latex" ? (
              <InlineMath key={i} latex={item.latex} onValueClick={onValue ? (id) => onValue(id) : undefined} />
            ) : (
              <MatrixDisplay
                key={i}
                rows={item.rows}
                delimiter={item.delimiter}
                augmented={item.augmented}
                highlight={item.highlight}
                colTones={item.delimiter !== "bars" && !item.augmented && item.rows.length === columnTones?.length && item.rows[0]?.length === columnTones.length ? columnTones : undefined}
                size={compact ? "s" : "m"}
                onCellClick={
                  onValue && item.cellValues
                    ? (row, col) => {
                        const id = item.cellValues?.[row]?.[col];
                        if (id) onValue(id);
                      }
                    : undefined
                }
              />
            ),
      );
      // What is written before a matrix (its name, an equals sign, a factor) stays on its line.
      const groups: ReactNode[][] = [[]];
      block.items.forEach((item, i) => {
        groups[groups.length - 1]!.push(shown[i]);
        if (item.kind !== "latex" && i < block.items.length - 1) groups.push([]);
      });
      return (
        <div className={styles.matrices}>
          {groups.map((group, i) => (
            <span key={i} className={styles.matricesGroup}>
              {group}
            </span>
          ))}
        </div>
      );
    }
    case "table": {
      const cell = (content: TableCell) => ("latex" in content ? <InlineMath latex={content.latex} onValueClick={onValue ? (id) => onValue(id) : undefined} /> : <RichText text={content.text} />);
      // An empty corner is no heading: it is left as a plain cell.
      return <DataTableDisplay align="start" columns={block.head.map((content) => ("latex" in content && plainMath(content.latex) === "" ? "" : cell(content)))} columnNames={block.head.map((content) => ("latex" in content && !content.latex.includes("htmlData") ? plainMath(content.latex) : undefined))} rows={block.rows.map((row) => row.map(cell))} highlight={block.highlight} />;
    }
    case "tree": {
      const cell = (content: TableCell) => ("latex" in content ? <InlineMath latex={content.latex} onValueClick={onValue ? (id) => onValue(id) : undefined} /> : <RichText text={content.text} />);
      return (
        <TreeDisplay
          label={t(block.titleKey)}
          nodes={block.nodes.map((node) => ({ id: node.id, parent: node.parent, name: <InlineMath latex={node.name} />, branch: node.branch && cell(node.branch), lines: node.lines.map(cell), leaf: node.leaf, marked: node.marked }))}
        />
      );
    }
    case "variation-table":
      return <VariationTable variable={block.variable} signLabel={block.signLabel} funcLabel={block.funcLabel} points={block.points} intervals={block.intervals} onValueClick={onValue} />;
    case "chart":
      return <ChartView block={block} />;
    case "plot": {
      const chart = (
        <PlaneChart
          title={t(block.titleKey)}
          window={block.window}
          xLabel={block.xLabel}
          yLabel={block.yLabel}
          region={block.region}
          regionName={block.regionKey ? t(block.regionKey) : undefined}
          lines={block.lines}
          contours={block.contours}
          arrows={block.arrows}
          points={block.points}
          curves={block.curves}
          onPointClick={onValue}
        />
      );
      if (!drawing.blocks.includes(block)) return chart;
      // While pinned it is shown beside or above the explanation instead of here.
      return drawing.pinned ? null : <Pinned>{chart}</Pinned>;
    }
    case "system":
      if (display === "brace") return <SystemDisplay rows={block.brace.rows} labels={block.brace.labels} />;
      return (
        <MatrixDisplay
          rows={block.matrix.rows}
          augmented={block.matrix.augmented}
          colHeads={block.matrix.colHeads}
          highlight={block.matrix.highlight}
          rowNotes={block.matrix.rowNotes.some(Boolean) ? block.matrix.rowNotes : undefined}
          size={compact ? "s" : "m"}
          onCellClick={
            onValue
              ? (row, col) => {
                  const id = block.matrix.cellValues[row]?.[col];
                  if (id) onValue(id);
                }
              : undefined
          }
        />
      );
  }
}

/**
 * A titled child step, folded or open. A summary is itself the control, so the values and words of
 * its title only answer the mouse there: their keyboard buttons stand just before it, outside.
 */
function StepDetail({ step }: { step: Step }) {
  const context = useTrace();
  const { trace, onValue, onConcept } = context;
  const title = useRef<HTMLSpanElement>(null);
  const [names, setNames] = useState<string[]>([]);
  // A title that is mathematics alone gives the summary no name that every tool reads.
  const [summaryName, setSummaryName] = useState<string>();
  const targets = () => [...(title.current?.querySelectorAll<HTMLElement>("[data-v], [data-concept]") ?? [])];
  useLayoutEffect(() => {
    const opens = targets().filter((element) => (element.dataset["v"] ? onValue : onConcept));
    const next = opens.map((element) => {
      const value = element.dataset["v"] ? trace?.values[element.dataset["v"]] : undefined;
      return value ? plainMath(value.latex) : (element.textContent ?? "");
    });
    setNames((current) => (current.join("\n") === next.join("\n") ? current : next));
    const words = title.current?.cloneNode(true) as HTMLElement | undefined;
    words?.querySelectorAll(".katex").forEach((element) => element.remove());
    const sources = [...(title.current?.querySelectorAll("annotation") ?? [])].map((element) => plainMath(element.textContent ?? ""));
    setSummaryName(words?.textContent?.trim() ? undefined : sources.join(", ") || undefined);
  });
  return (
    <>
      <ValueKeys label={t("ui.value.keys.title")} items={names} target={(index) => targets()[index] ?? null} />
      <details className={styles.substep} open={!step.collapsed} data-step={step.id} data-kind={step.kind}>
        <summary className={styles.substepTitle} aria-label={summaryName}>
          <TraceContext.Provider value={{ ...context, mouseOnly: true }}>
            <span ref={title}>{step.title && <RichText text={step.title} />}</span>
          </TraceContext.Provider>
        </summary>
        <div className={styles.substepBody}>
          <StepBody step={step} />
        </div>
      </details>
    </>
  );
}

/** What a step shows: its blocks and its titled children, each folded or open as the solver decided.
 * A child that says where it belongs (`after`) is placed there; the others come after the blocks. */
export function StepBody({ step }: { step: Step }) {
  const { trace } = useTrace();
  const children = trace ? step.children.map((id) => trace.steps.find((s) => s.id === id)).filter((child): child is Step => Boolean(child?.title)) : [];
  const detail = (child: Step) => <StepDetail key={child.id} step={child} />;
  const placed = (index: number) => children.filter((child) => child.after !== undefined && Math.min(child.after, step.blocks.length) === index).map(detail);
  return (
    <>
      {step.blocks.map((block, i) => (
        <Fragment key={i}>
          {placed(i)}
          <BlockView block={block} />
        </Fragment>
      ))}
      {placed(step.blocks.length)}
      {children.filter((child) => child.after === undefined).map(detail)}
    </>
  );
}

export function StepView({ step, number }: { step: Step; number?: number }) {
  return (
    <section className={styles.step} data-step={step.id} data-kind={step.kind}>
      {step.title && (
        <h3 className={styles.stepTitle}>
          {number !== undefined && <span className={styles.stepNumber}>{number}</span>}
          <span>
            <RichText text={step.title} />
          </span>
        </h3>
      )}
      <StepBody step={step} />
    </section>
  );
}

/** What the conclusion states: its results, and the formula written right under one (the values themselves). */
function resultsOf(trace: Trace): Block[] {
  return trace.conclusion.filter((block, i) => block.type === "result" || (block.type === "math" && trace.conclusion[i - 1]?.type === "result"));
}

/** The answer before the explanation: an explanation is several screens long and its result is at the bottom. */
function TopResult({ blocks, beside }: { blocks: Block[]; beside: boolean }) {
  return (
    <section className={styles.topResult} data-beside={beside || undefined} data-testid="top-result" data-print="hide" aria-label={t("trace.result")}>
      <ResultBox tone={blocks.some((block) => block.type === "result" && block.tone === "rejected") ? "rejected" : "result"}>
        {blocks.map((block, i) =>
          block.type === "result" ? (
            <div key={i}>
              <RichText text={block.text} />
            </div>
          ) : (
            <BlockView key={i} block={block} />
          ),
        )}
      </ResultBox>
    </section>
  );
}

/** The part being read: the last whose heading has passed the upper part of the visible zone. */
function useReadPhase(article: RefObject<HTMLElement | null>, ids: string[]): [string, (id: string) => void] {
  const [current, setCurrent] = useState(ids[0] ?? "");
  const key = ids.join(" ");
  useEffect(() => {
    const element = article.current;
    if (!element) return;
    const scroller = scrollerOf(element);
    const update = () => {
      const view = scroller?.getBoundingClientRect() ?? { top: 0, height: window.innerHeight };
      // A drawing pinned above the text holds the top of the zone: a part is read below it.
      const cover = element.dataset.layout === "top" ? (element.querySelector<HTMLElement>('[data-testid="pinned-slot"]')?.offsetHeight ?? 0) : 0;
      const line = view.top + cover + view.height * PHASE_LINE;
      const atEnd = scroller ? scroller.scrollTop > 0 && scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 2 : false;
      let read = ids[0] ?? "";
      for (const id of ids) {
        const phase = element.querySelector(`[data-phase="${CSS.escape(id)}"]`);
        if (phase && (atEnd || phase.getBoundingClientRect().top <= line)) read = id;
      }
      setCurrent(read);
    };
    update();
    document.addEventListener("scroll", update, true);
    window.addEventListener("resize", update);
    return () => {
      document.removeEventListener("scroll", update, true);
      window.removeEventListener("resize", update);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [article, key]);
  return [current, setCurrent];
}

/**
 * The parts of the explanation on one line, the one being read marked. It stays at the top while
 * scrolling, except above a pinned drawing, which already holds that place.
 */
function Outline({ entries, article, sticky, beside }: { entries: { id: string; titleKey: string }[]; article: RefObject<HTMLElement | null>; sticky: boolean; beside: boolean }) {
  const nav = useRef<HTMLElement>(null);
  const [current, setCurrent] = useReadPhase(article, entries.map((entry) => entry.id));
  // The line scrolls sideways when it is too long: the marked part stays on it.
  useEffect(() => {
    const line = nav.current;
    const marked = line?.querySelector<HTMLElement>("[aria-current]");
    if (!line || !marked) return;
    const start = marked.offsetLeft - line.offsetLeft;
    const end = start + marked.offsetWidth;
    if (start < line.scrollLeft) line.scrollLeft = start;
    else if (end > line.scrollLeft + line.clientWidth) line.scrollLeft = end - line.clientWidth;
  }, [current]);
  const go = (id: string) => {
    const element = article.current;
    const heading = element?.querySelector<HTMLElement>(`[data-phase="${CSS.escape(id)}"] > h2`);
    const scroller = element && scrollerOf(element);
    if (!element || !heading || !scroller) return;
    // What stays at the top of the zone must not cover the heading.
    const cover = sticky ? nav.current : element.querySelector<HTMLElement>('[data-testid="pinned-slot"]');
    const top = scroller.scrollTop + heading.getBoundingClientRect().top - scroller.getBoundingClientRect().top - (cover?.offsetHeight ?? 0);
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    heading.focus({ preventScroll: true });
    scroller.scrollTo({ top, behavior: still ? "auto" : "smooth" });
    setCurrent(id);
  };
  return (
    <nav ref={nav} className={styles.outline} data-sticky={sticky || undefined} data-beside={beside || undefined} data-testid="outline" data-print="hide" aria-label={t("trace.outline")}>
      {entries.map((entry) => (
        <Button key={entry.id} size="s" variant={entry.id === current ? "secondary" : "ghost"} aria-current={entry.id === current ? "location" : undefined} onClick={() => go(entry.id)}>
          {t(entry.titleKey)}
        </Button>
      ))}
    </nav>
  );
}

export function Explanation({ trace, outline = true }: { trace: Trace; /** False for the short readout of a visual page. */ outline?: boolean }) {
  const top = trace.steps.filter((step) => step.parentId === null);
  let number = 0;
  const article = useRef<HTMLElement>(null);
  const wanted = useStore((s) => s.pinGraph);
  const printing = usePrinting();
  const side = useSideColumn(article);
  // Every drawing of a step can be pinned, unless the solver says it only belongs to its step (`pin: false`).
  const drawings = useMemo(() => trace.steps.flatMap((step) => step.blocks.filter((block) => block.type === "plot" && block.pin !== false).map((block) => ({ block, stepId: step.id }))), [trace]);
  const blocks = useMemo(() => drawings.map((drawing) => drawing.block), [drawings]);
  const pinned = wanted && !printing && drawings.length > 0;
  const [current, show] = useReadDrawing(article, useMemo(() => drawings.map((drawing) => drawing.stepId), [drawings]), pinned);
  const context = useMemo(() => ({ blocks, pinned }), [blocks, pinned]);
  const phases = trace.phases.filter((phase) => top.some((step) => step.phase === phase.id));
  const entries = [...phases, { id: "conclusion", titleKey: "trace.conclusion" }];
  const results = useMemo(() => resultsOf(trace), [trace]);
  const none = useMemo(() => ({ blocks: [], pinned: false }), []);
  return (
    <>
      {!printing && outline && results.length > 0 && <TopResult blocks={results} beside={pinned && side} />}
      {!printing && outline && entries.length > 1 && <Outline entries={entries} article={article} sticky={!pinned || side} beside={pinned && side} />}
      <article ref={article} className={cx(styles.explanation, pinned && side && styles.sideLayout)} data-testid="explanation" data-layout={pinned ? (side ? "side" : "top") : undefined}>
        {pinned && (
          <div className={styles.pinnedSlot} data-testid="pinned-slot">
            <Pinned
              extra={
                drawings.length > 1 && (
                  <span className={styles.pager}>
                    <IconButton size="s" label={t("ui.plane.previous")} disabled={current === 0} onClick={() => show(current - 1)}>
                      <ChevronLeft />
                    </IconButton>
                    <span className={styles.pagerCount} data-testid="pinned-count">
                      {t("ui.plane.count", { index: current + 1, total: drawings.length })}
                    </span>
                    <IconButton size="s" label={t("ui.plane.next")} disabled={current === drawings.length - 1} onClick={() => show(current + 1)}>
                      <ChevronRight />
                    </IconButton>
                  </span>
                )
              }
            >
              <PinnedDrawing.Provider value={none}>
                {drawings.map((drawing, i) => (
                  <div key={i} hidden={i !== current} data-drawing={drawing.stepId}>
                    <BlockView block={drawing.block} />
                  </div>
                ))}
              </PinnedDrawing.Provider>
            </Pinned>
          </div>
        )}
        <PinnedDrawing.Provider value={context}>
          <FadeContent trigger="mount" duration={0.3} stagger={0.04} className={styles.flow}>
            <div>
              {trace.intro.map((block, i) => (
                <BlockView key={i} block={block} />
              ))}
            </div>
            {trace.phases.map((phase) => {
              const steps = top.filter((step) => step.phase === phase.id);
              if (steps.length === 0) return null;
              return (
                <div key={phase.id} data-phase={phase.id}>
                  <h2 className={styles.phase} tabIndex={-1}>{t(phase.titleKey)}</h2>
                  {steps.map((step) => (
                    <StepView key={step.id} step={step} number={++number} />
                  ))}
                </div>
              );
            })}
            <div data-phase="conclusion">
              <h2 className={styles.phase} tabIndex={-1}>{t("trace.conclusion")}</h2>
              {trace.conclusion.map((block, i) => (
                <BlockView key={i} block={block} />
              ))}
            </div>
          </FadeContent>
        </PinnedDrawing.Provider>
      </article>
    </>
  );
}

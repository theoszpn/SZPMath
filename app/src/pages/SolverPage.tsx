// The skeleton of every `solver` and `data` page (SPEC §7, §9.4): the form on the left, the
// explanation or the practice on the right, and everything around them that is the same on
// every page: remembering the input, running the engine, Ctrl+Entrée, examples, the inspector,
// the formula sheet, export, the history, new exercises. A page gives its fields and little else.
import { Lightbulb, Play, Shuffle } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Button } from "../components/Button";
import { Segmented } from "../components/Choice";
import { EmptyState, ErrorState, Progress, Skeleton } from "../components/Feedback";
import { Popover } from "../components/Surface";
import { pageTitleKey, type PageEntry } from "../curriculum/registry";
import { Kbd } from "../components/Feedback";
import { engine } from "../engine/client";
import type { Trace } from "../engine/protocol";
import { t } from "../i18n";
import { exportPdf, exportPng } from "../platform/export";
import { isMac, modifierName } from "../platform/keys";
import { addHistory, type HistoryRecord } from "../platform/storage";
import { PageBody, PageHeader, type PageMode } from "../shell/PageScaffold";
import { useStore } from "../state/store";
import { TraceContext } from "../trace/context";
import { BlockView, Explanation } from "../trace/Explanation";
import { useFormulaSheet } from "../trace/FormulaSheet";
import { useInspector } from "../trace/InspectorHost";
import { Practice, type GuideProps, type PracticeProps } from "../trace/practice/Practice";
import practiceStyles from "../trace/practice/Practice.module.css";
import { NoteText } from "../trace/RichText";
import styles from "../trace/Trace.module.css";
import TextType from "../vendor/react-bits/TextType";
import { usePageState } from "./usePageState";
import { useEngineStatus, useSolve } from "./useSolve";

type Level = "1" | "2" | "3";

export interface FormContext<I> {
  input: I;
  /** Changes some fields of the input. */
  set: (patch: Partial<I>) => void;
  /** The field path the engine refused (`matrix.1.2`), to mark it. */
  invalidField: string | null | undefined;
}

export interface SolverPageProps<I extends object> {
  page: PageEntry;
  /** Id of the solver in the engine; also the name of the page's examples and formula sheet. */
  solver: string;
  /** The empty form. */
  initial: I;
  /** Fields that keep their content across the pages of a module (the data of a series). */
  shared?: { key: string; fields: (keyof I)[] };
  /** True when nothing has been typed yet. */
  isBlank: (input: I) => boolean;
  /** Built-in examples (`content/fr/examples/<page>.json`). */
  examples: { id: string; name: string; input: unknown }[];
  /** Label of the main button. */
  actionLabel: string;
  /** The fields, built from shared input components. */
  form: (form: FormContext<I>) => ReactNode;
  /** What a solved input adds to the history, one entry per field worth finding again. */
  remember?: (input: I) => { type: HistoryRecord["type"]; value: unknown }[];
  /** Practice mode. Omit for a page without it. */
  practice?: {
    /** The state the answers apply to, passed to the solver's `check`. Default: the input echoed by the trace. */
    context?: (trace: Trace) => unknown;
    /** Size and headings of a matrix answer, when a question does not give its own. */
    matrixShape?: (trace: Trace) => PracticeProps["matrixShape"];
    /** Step-by-step help for a question that decomposes. */
    guide?: (props: GuideProps, trace: Trace) => ReactNode;
    /** Turns a generated exercise into the form's input. Default: the exercise is the input. */
    fromExercise?: (exercise: unknown, current: I) => I;
  };
}

export function SolverPage<I extends object>(props: SolverPageProps<I>) {
  const { page, solver } = props;
  const pageKey = `${page.module}/${page.id}`;
  const [stored, setStored] = usePageState<I>(solver, props.initial);
  const [common, setCommon] = usePageState<Partial<I> | undefined>(props.shared?.key ?? `${solver}:none`, undefined);
  const input = useMemo(() => (common ? { ...stored, ...common } : stored), [stored, common]);
  const fields = props.shared?.fields;
  const setInput = useCallback(
    (next: I) => {
      setStored(next);
      if (fields) setCommon(Object.fromEntries(fields.map((f) => [f, next[f]])) as Partial<I>);
    },
    [setStored, setCommon, fields],
  );
  const [mode, setMode] = useState<PageMode>("explanation");
  const [level, setLevel] = useState<Level>("2");
  const [examplesOpen, setExamplesOpen] = useState(false);
  const examplesButton = useRef<HTMLSpanElement>(null);
  const inputError = useRef<HTMLSpanElement>(null);
  const display = useStore((s) => s.systemDisplay);
  const engineStatus = useEngineStatus();
  const { state, solve, reset } = useSolve(solver);
  const trace = state.status === "done" ? state.trace : undefined;
  const inspector = useInspector(trace);
  const closeInspector = inspector.close;
  const formulas = useFormulaSheet(solver);
  const { remember, isBlank } = props;

  const run = useCallback(
    (next: I = input, keep = true) => {
      closeInspector();
      void solve(next).then(() => {
        if (keep) for (const entry of remember?.(next) ?? []) void addHistory({ ...entry, page: pageKey });
      });
    },
    [solve, input, closeInspector, remember, pageKey],
  );

  // Ctrl+Entrée runs the page's main action. The guided tour runs it too, on its own example, which
  // it asks to keep out of the history (SPEC §8.12).
  useEffect(() => {
    const onRun = (event: Event) => run(undefined, (event as CustomEvent<{ remember?: boolean } | null>).detail?.remember !== false);
    window.addEventListener("szp:run", onRun);
    return () => window.removeEventListener("szp:run", onRun);
  }, [run]);

  // The guided tour shows both modes of the page (SPEC §8.12).
  useEffect(() => {
    const onMode = (event: Event) => setMode((event as CustomEvent<PageMode>).detail);
    window.addEventListener("szp:mode", onMode);
    return () => window.removeEventListener("szp:mode", onMode);
  }, []);

  // Practice needs the reference trace of what was typed.
  useEffect(() => {
    if (mode === "practice" && state.status === "idle" && engineStatus === "ready" && !isBlank(input)) run();
  }, [mode, state.status, engineStatus, input, run, isBlank]);

  const load = (next: I) => {
    setInput(next);
    run(next);
  };
  const newExercise = async () => {
    const exercise = await engine.generate<unknown>(solver, Number(level), Math.floor(Math.random() * 1e9));
    load(props.practice?.fromExercise ? props.practice.fromExercise(exercise, input) : (exercise as I));
  };
  const onExport = (format: "pdf" | "png") => {
    const element = document.querySelector<HTMLElement>("[data-export]");
    if (format === "pdf") void exportPdf(t(pageTitleKey(page)));
    else if (element) void exportPng(element, t(pageTitleKey(page)));
  };

  // A refused input is explained next to the form: bring the message into view when the form is long.
  useEffect(() => {
    if (state.status === "invalid") inputError.current?.scrollIntoView?.({ block: "nearest" });
  }, [state]);

  const form = (
    <div className={styles.inputColumn}>
      {props.form({ input, set: (patch) => setInput({ ...input, ...patch }), invalidField: state.status === "invalid" ? state.field : undefined })}
      {state.status === "invalid" && (
        <span ref={inputError} className={styles.inputError} role="alert">
          <NoteText noteKey={state.messageKey} params={state.params} />
        </span>
      )}
      <div className={`${styles.inputRow} ${styles.actionRow}`}>
        <Button variant="primary" size="l" icon={<Play />} loading={state.status === "running"} disabled={engineStatus !== "ready"} onClick={() => run()} title={t("keys.run", { mod: modifierName() })} aria-keyshortcuts={isMac() ? "Meta+Enter" : "Control+Enter"} data-testid="solve">
          {props.actionLabel}
        </Button>
        {/* The button already names its shortcut to assistive technology and in its tooltip. */}
        <span className={styles.keyHint} data-testid="key-hint" aria-hidden>
          <Kbd>{t("keys.run.short", { mod: modifierName() })}</Kbd>
        </span>
        {/* The secondary buttons stay together: when the main label is long they go to the next line as a pair. */}
        <span className={styles.inputRowRest}>
          {props.examples.length > 0 && (
            <span ref={examplesButton} data-tour="examples">
              <Button onClick={() => setExamplesOpen(!examplesOpen)}>{t("ui.examples")}</Button>
            </span>
          )}
          <Button
            variant="ghost"
            onClick={() => {
              setInput(props.initial);
              reset();
              closeInspector();
            }}
          >
            {t("ui.clear")}
          </Button>
        </span>
        <Popover open={examplesOpen} onClose={() => setExamplesOpen(false)} anchor={examplesButton.current} label={t("ui.examples")}>
          {props.examples.map((example) => (
            <button
              key={example.id}
              type="button"
              className={styles.exampleItem}
              onClick={() => {
                setExamplesOpen(false);
                load(example.input as I);
              }}
            >
              {example.name}
            </button>
          ))}
        </Popover>
      </div>
    </div>
  );

  const newExerciseRow = (
    <div className={practiceStyles.newRow}>
      <Segmented<Level>
        size="s"
        label={t("practice.level")}
        value={level}
        onChange={setLevel}
        options={[
          { value: "1", label: t("practice.level.1") },
          { value: "2", label: t("practice.level.2") },
          { value: "3", label: t("practice.level.3") },
        ]}
      />
      <Button icon={<Shuffle />} disabled={engineStatus !== "ready"} onClick={() => void newExercise()} data-testid="new-exercise">
        {t("practice.new")}
      </Button>
    </div>
  );

  const practising = mode === "practice" && props.practice !== undefined;
  // What was opened on the explanation has no place in practice: it may show the answer, over its buttons.
  useEffect(() => {
    if (practising) closeInspector();
  }, [practising, closeInspector]);
  let output: ReactNode;
  if (state.status === "failed") {
    output = (
      <ErrorState title={t("page.error.title")} action={<Button onClick={() => run()}>{t("ui.retry")}</Button>}>
        {t("page.error.body")}
      </ErrorState>
    );
  } else if (engineStatus === "loading") {
    output = (
      <div className={styles.engineWait} data-testid="engine-wait">
        <p>{t("page.engine.loading")}</p>
        <Progress label={t("page.engine.loading")} />
        <Skeleton lines={4} />
      </div>
    );
  } else if (trace && practising && props.practice) {
    const practice = props.practice;
    // The statement is what the explanation opens with, without its sentences.
    const statement = trace.intro.filter((block) => block.type !== "paragraph");
    output = (
      <TraceContext.Provider value={{ trace, display, onConcept: inspector.context.onConcept }}>
        <Practice
          key={JSON.stringify(trace.input)}
          page={solver}
          pageKey={pageKey}
          trace={trace}
          context={practice.context ? practice.context(trace) : trace.input}
          statement={statement.map((block, i) => (
            <BlockView key={i} block={block} />
          ))}
          matrixShape={practice.matrixShape?.(trace)}
          guide={practice.guide ? (guideProps) => practice.guide?.(guideProps, trace) : undefined}
          onShowExplanation={() => setMode("explanation")}
          footer={newExerciseRow}
        />
      </TraceContext.Provider>
    );
  } else if (trace) {
    output = (
      <TraceContext.Provider value={{ trace, display, ...inspector.context }}>
        <div className={styles.exported} data-export>
          <h1 className={styles.printTitle} data-print="only">
            {t(pageTitleKey(page))}
          </h1>
          <Explanation trace={trace} />
        </div>
      </TraceContext.Provider>
    );
  } else if (practising) {
    output = (
      <EmptyState icon={<Shuffle />} title={t("practice.empty.title")} action={newExerciseRow}>
        {t("practice.empty.body")}
      </EmptyState>
    );
  } else {
    output = (
      <EmptyState icon={<Lightbulb />} title={t("page.empty.title")}>
        <TextType as="span" className={styles.hint} text={t("page.empty.hint")} typingSpeed={22} loop={false} showCursor={false} />
      </EmptyState>
    );
  }

  return (
    <>
      <PageHeader page={page} mode={mode} onModeChange={setMode} onFormulas={formulas.open} onExport={trace && mode === "explanation" ? onExport : undefined} />
      <PageBody
        page={page}
        input={form}
        output={output}
        overlay={
          <>
            {inspector.element}
            {formulas.element}
          </>
        }
      />
    </>
  );
}

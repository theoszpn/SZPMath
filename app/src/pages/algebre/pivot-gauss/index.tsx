// Pivot de Gauss: the template page. A page provides its input form and wires the shared
// pieces together; everything mathematical comes from the engine as a trace.
import { Lightbulb, Play, Shuffle } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import examples from "../../../../content/fr/examples/pivot-gauss.json";
import { Button } from "../../../components/Button";
import { Segmented } from "../../../components/Choice";
import { EmptyState, ErrorState, Progress, Skeleton } from "../../../components/Feedback";
import { InputActions } from "../../../components/InputActions";
import { gridToText, MatrixInput, parseGrid } from "../../../components/math/MatrixInput";
import { MatrixPreview } from "../../../components/math/MatrixPreview";
import { Popover, Tag } from "../../../components/Surface";
import { pageTitleKey, visiblePages, type PageEntry } from "../../../curriculum/registry";
import { engine } from "../../../engine/client";
import type { SystemBlock } from "../../../engine/protocol";
import { t } from "../../../i18n";
import { exportPdf, exportPng } from "../../../platform/export";
import { addHistory } from "../../../platform/storage";
import { PageBody, PageHeader, type PageMode } from "../../../shell/PageScaffold";
import { useHistory } from "../../../state/records";
import { useStore, type SystemDisplay } from "../../../state/store";
import { TraceContext } from "../../../trace/context";
import { BlockView, Explanation } from "../../../trace/Explanation";
import { useFormulaSheet } from "../../../trace/FormulaSheet";
import { useInspector } from "../../../trace/InspectorHost";
import { Practice } from "../../../trace/practice/Practice";
import practiceStyles from "../../../trace/practice/Practice.module.css";
import { NoteText } from "../../../trace/RichText";
import styles from "../../../trace/Trace.module.css";
import TextType from "../../../vendor/react-bits/TextType";
import { usePageState } from "../../usePageState";
import { useEngineStatus, useSolve } from "../../useSolve";
import { RowOperationGuide } from "./RowOperationGuide";

const PAGE = "pivot-gauss";
const PAGE_KEY = "algebre/pivot-gauss";
type Method = "gauss" | "gauss-jordan";
type Level = "1" | "2" | "3";
interface Input {
  matrix: string[][];
  method: Method;
}

const EMPTY: Input = { matrix: Array.from({ length: 3 }, () => ["", "", "", ""]), method: "gauss" };
const heads = (unknowns: number) => [...Array.from({ length: unknowns }, (_, j) => `x_{${j + 1}}`), "b"];
const isBlank = (matrix: string[][]) => matrix.every((row) => row.every((cell) => cell.trim() === ""));
const titleOf = (key: string) => {
  const entry = visiblePages.find((p) => `${p.module}/${p.id}` === key);
  return entry ? t(pageTitleKey(entry)) : key;
};

export default function PivotGaussPage({ page }: { page: PageEntry }) {
  const [input, setInput] = usePageState<Input>(PAGE, EMPTY);
  const [mode, setMode] = useState<PageMode>("explanation");
  const [level, setLevel] = useState<Level>("2");
  const [examplesOpen, setExamplesOpen] = useState(false);
  const examplesButton = useRef<HTMLSpanElement>(null);
  const display = useStore((s) => s.systemDisplay);
  const clipboard = useStore((s) => s.clipboard);
  const set = useStore((s) => s.set);
  const engineStatus = useEngineStatus();
  const history = useHistory("matrix");
  const { state, solve, reset } = useSolve(PAGE);
  const trace = state.status === "done" ? state.trace : undefined;
  const inspector = useInspector(trace);
  const closeInspector = inspector.close;
  const formulas = useFormulaSheet(PAGE);

  const run = useCallback(
    (next: Input = input) => {
      closeInspector();
      void solve(next).then(() => void addHistory({ type: "matrix", value: next.matrix, page: PAGE_KEY }));
    },
    [solve, input, closeInspector],
  );

  // Ctrl+Entrée runs the page's main action.
  useEffect(() => {
    const onRun = () => run();
    window.addEventListener("szp:run", onRun);
    return () => window.removeEventListener("szp:run", onRun);
  }, [run]);

  // Practice needs the reference trace of the system that was typed.
  useEffect(() => {
    if (mode === "practice" && state.status === "idle" && engineStatus === "ready" && !isBlank(input.matrix)) run();
  }, [mode, state.status, engineStatus, input.matrix, run]);

  const load = (next: Input) => {
    setInput(next);
    run(next);
  };
  const newExercise = async () => {
    const exercise = await engine.generate<Input>(PAGE, Number(level), Math.floor(Math.random() * 1e9));
    load({ ...exercise, method: "gauss" });
  };
  const copy = () => {
    set({ clipboard: { type: "matrix", value: input.matrix } });
    void navigator.clipboard?.writeText(gridToText(input.matrix)).catch(() => undefined);
  };
  const paste = async () => {
    if (clipboard?.type === "matrix") {
      setInput({ ...input, matrix: clipboard.value as string[][] });
      return;
    }
    const text = await navigator.clipboard?.readText().catch(() => "");
    const grid = text ? parseGrid(text) : [];
    const width = Math.max(0, ...grid.map((row) => row.length));
    if (grid.length > 0 && width >= 2) setInput({ ...input, matrix: grid.slice(0, 6).map((row) => Array.from({ length: Math.min(width, 7) }, (_, c) => row[c] ?? "")) });
  };
  const onExport = (format: "pdf" | "png") => {
    const element = document.querySelector<HTMLElement>("[data-export]");
    if (format === "pdf") void exportPdf(t(pageTitleKey(page)));
    else if (element) void exportPng(element, t(pageTitleKey(page)));
  };

  const invalidCell = state.status === "invalid" && state.field?.startsWith("matrix.") ? state.field.slice(7).replace(".", ",") : undefined;
  const unknowns = (input.matrix[0]?.length ?? 2) - 1;

  const form = (
    <div className={styles.inputColumn}>
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>
          {t("gauss.input.system")}
          <InputActions
            history={history.map((record) => ({ id: String(record.id), preview: <MatrixPreview rows={record.value as string[][]} augmented={1} />, source: titleOf(record.page) }))}
            onPick={(id) => {
              const record = history.find((r) => String(r.id) === id);
              if (record) setInput({ ...input, matrix: record.value as string[][] });
            }}
            onCopy={copy}
            onPaste={() => void paste()}
          />
        </span>
        <MatrixInput
          label={t("gauss.input.system")}
          value={input.matrix}
          onChange={(matrix) => setInput({ ...input, matrix })}
          augmented={1}
          colHeads={heads(unknowns)}
          maxRows={6}
          maxCols={7}
          invalid={invalidCell ? new Set([invalidCell]) : undefined}
        />
        {state.status === "invalid" && (
          <span className={styles.inputError} role="alert">
            <NoteText noteKey={state.messageKey} params={state.params} />
          </span>
        )}
      </div>
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>{t("gauss.input.method")}</span>
        <div className={styles.inputRow}>
          <Segmented<Method>
            label={t("gauss.input.method")}
            value={input.method}
            onChange={(method) => setInput({ ...input, method })}
            options={[
              { value: "gauss", label: t("gauss.method.gauss") },
              { value: "gauss-jordan", label: t("gauss.method.gauss-jordan") },
            ]}
          />
          {input.method === "gauss-jordan" && <Tag tone="note">{t("label.hors-programme")}</Tag>}
        </div>
      </div>
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>{t("display.label")}</span>
        <div className={styles.inputRow}>
          <Segmented<SystemDisplay>
            size="s"
            label={t("display.label")}
            value={display}
            onChange={(value) => set({ systemDisplay: value })}
            options={[
              { value: "matrix", label: t("display.matrix") },
              { value: "brace", label: t("display.brace") },
            ]}
          />
        </div>
      </div>
      <div className={styles.inputRow}>
        <Button variant="primary" size="l" icon={<Play />} loading={state.status === "running"} disabled={engineStatus !== "ready"} onClick={() => run()} data-testid="solve">
          {t("gauss.action.solve")}
        </Button>
        <span ref={examplesButton}>
          <Button onClick={() => setExamplesOpen(!examplesOpen)}>{t("ui.examples")}</Button>
        </span>
        <Button variant="ghost" onClick={() => { setInput(EMPTY); reset(); closeInspector(); }}>
          {t("ui.clear")}
        </Button>
        <Popover open={examplesOpen} onClose={() => setExamplesOpen(false)} anchor={examplesButton.current} label={t("ui.examples")}>
          {examples.map((example) => (
            <button key={example.id} type="button" className={styles.exampleItem} onClick={() => { setExamplesOpen(false); load(example.input as Input); }}>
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

  let output;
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
  } else if (trace && mode === "practice") {
    const system = trace.intro.find((block): block is SystemBlock => block.type === "system");
    const matrix = trace.input["matrix"] as string[][];
    output = (
      <TraceContext.Provider value={{ trace, display, onConcept: inspector.context.onConcept }}>
        <Practice
          key={JSON.stringify(trace.input)}
          page={PAGE}
          pageKey={PAGE_KEY}
          trace={trace}
          context={{ matrix }}
          statement={system && <BlockView block={system} />}
          matrixShape={{ rows: matrix.length, cols: matrix[0]?.length ?? 0, augmented: 1, colHeads: heads((matrix[0]?.length ?? 2) - 1) }}
          guide={({ question, onSolved }) =>
            question.kind === "gauss.echelon" && system ? (
              <RowOperationGuide page={PAGE} initial={{ rows: matrix, latex: system.matrix.rows }} colHeads={system.matrix.colHeads} onSolved={onSolved} />
            ) : undefined
          }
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
  } else if (mode === "practice") {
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
      <PageBody page={page} input={form} output={output} overlay={
          <>
            {inspector.element}
            {formulas.element}
          </>
        }
      />
    </>
  );
}


// Pivot de Gauss: the template page. A page provides its input form and wires the shared
// pieces together; everything mathematical comes from the engine as a trace.
import { Lightbulb, Play } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import examples from "../../../../content/fr/examples/pivot-gauss.json";
import { Button } from "../../../components/Button";
import { Segmented } from "../../../components/Choice";
import { EmptyState, ErrorState, Progress, Skeleton } from "../../../components/Feedback";
import { InputActions } from "../../../components/InputActions";
import { MatrixInput } from "../../../components/math/MatrixInput";
import { Popover, Tag } from "../../../components/Surface";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import { PageBody, PageHeader, type PageMode } from "../../../shell/PageScaffold";
import { useStore, type SystemDisplay } from "../../../state/store";
import { TraceContext } from "../../../trace/context";
import { Explanation } from "../../../trace/Explanation";
import { useInspector } from "../../../trace/InspectorHost";
import { NoteText } from "../../../trace/RichText";
import styles from "../../../trace/Trace.module.css";
import TextType from "../../../vendor/react-bits/TextType";
import { usePageState } from "../../usePageState";
import { useEngineStatus, useSolve } from "../../useSolve";

const PAGE = "pivot-gauss";
type Method = "gauss" | "gauss-jordan";
interface Input {
  matrix: string[][];
  method: Method;
}

const EMPTY: Input = { matrix: Array.from({ length: 3 }, () => ["", "", "", ""]), method: "gauss" };
const heads = (unknowns: number) => [...Array.from({ length: unknowns }, (_, j) => `x_{${j + 1}}`), "b"];

export default function PivotGaussPage({ page }: { page: PageEntry }) {
  const [input, setInput] = usePageState<Input>(PAGE, EMPTY);
  const [mode, setMode] = useState<PageMode>("explanation");
  const [examplesOpen, setExamplesOpen] = useState(false);
  const examplesButton = useRef<HTMLSpanElement>(null);
  const display = useStore((s) => s.systemDisplay);
  const set = useStore((s) => s.set);
  const engineStatus = useEngineStatus();
  const { state, solve, reset } = useSolve(PAGE);
  const trace = state.status === "done" ? state.trace : undefined;
  const inspector = useInspector(trace);

  const run = useCallback(() => {
    inspector.close();
    void solve(input);
  }, [solve, input, inspector]);

  // Ctrl+Entrée runs the page's main action.
  useEffect(() => {
    window.addEventListener("szp:run", run);
    return () => window.removeEventListener("szp:run", run);
  }, [run]);

  const invalidCell = state.status === "invalid" && state.field?.startsWith("matrix.") ? state.field.slice(7).replace(".", ",") : undefined;
  const unknowns = (input.matrix[0]?.length ?? 2) - 1;

  const form = (
    <div className={styles.inputColumn}>
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>
          {t("gauss.input.system")}
          <InputActions history={[]} onPick={() => undefined} onCopy={() => undefined} onPaste={() => undefined} />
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
        <Button variant="primary" size="l" icon={<Play />} loading={state.status === "running"} disabled={engineStatus !== "ready"} onClick={run} data-testid="solve">
          {t("gauss.action.solve")}
        </Button>
        <span ref={examplesButton}>
          <Button onClick={() => setExamplesOpen(!examplesOpen)}>{t("ui.examples")}</Button>
        </span>
        <Button variant="ghost" onClick={() => { setInput(EMPTY); reset(); inspector.close(); }}>
          {t("ui.clear")}
        </Button>
        <Popover open={examplesOpen} onClose={() => setExamplesOpen(false)} anchor={examplesButton.current} label={t("ui.examples")}>
          {examples.map((example) => (
            <button
              key={example.id}
              type="button"
              className={styles.exampleItem}
              onClick={() => {
                const next = example.input as Input;
                setInput(next);
                setExamplesOpen(false);
                inspector.close();
                void solve(next);
              }}
            >
              {example.name}
            </button>
          ))}
        </Popover>
      </div>
    </div>
  );

  let output;
  if (state.status === "done") {
    output = (
      <TraceContext.Provider value={{ trace: state.trace, display, ...inspector.context }}>
        <Explanation trace={state.trace} />
      </TraceContext.Provider>
    );
  } else if (state.status === "failed") {
    output = (
      <ErrorState title={t("page.error.title")} action={<Button onClick={run}>{t("ui.retry")}</Button>}>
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
  } else {
    output = (
      <EmptyState icon={<Lightbulb />} title={t("page.empty.title")}>
        <TextType as="span" className={styles.hint} text={t("page.empty.hint")} typingSpeed={22} loop={false} showCursor={false} />
      </EmptyState>
    );
  }

  return (
    <>
      <PageHeader page={page} mode={mode} onModeChange={setMode} />
      <PageBody page={page} input={form} output={output} overlay={inspector.element} />
    </>
  );
}

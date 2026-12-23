// Traceur de courbes: a `visual` page. Up to four functions in a window the reader moves and
// zooms; the engine samples them and finds roots, extrema and intersections.
import { Plus, X } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import examples from "../../../../content/fr/examples/traceur.json";
import { Button, IconButton } from "../../../components/Button";
import { Pinned } from "../../../components/charts/Pinned";
import { PlaneChart, type PlaneWindow } from "../../../components/charts/Plane";
import { EmptyState, Progress, Skeleton } from "../../../components/Feedback";
import { Field, TextField } from "../../../components/Field";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import type { Trace } from "../../../engine/protocol";
import { t } from "../../../i18n";
import { PageBody, PageHeader } from "../../../shell/PageScaffold";
import { useStore } from "../../../state/store";
import { TraceContext } from "../../../trace/context";
import { Explanation } from "../../../trace/Explanation";
import { useInspector } from "../../../trace/InspectorHost";
import { NoteText } from "../../../trace/RichText";
import styles from "../../../trace/Trace.module.css";
import { usePageState } from "../../usePageState";
import { useEngineStatus, useSolve } from "../../useSolve";
import visual from "../../Visual.module.css";

interface Input {
  functions: string[];
  xmin: string;
  xmax: string;
  ymin: string;
  ymax: string;
}

const MOST = 4;
const START: Input = examples[0]!.input;
const BOUNDS = ["xmin", "xmax", "ymin", "ymax"] as const;
const written = (value: number) => String(Number(value.toFixed(4)));

type Drawing = Extract<Trace["steps"][number]["blocks"][number], { type: "plot" }>;

export default function TraceurPage({ page }: { page: PageEntry }) {
  const [input, setInput] = usePageState<Input>("traceur", START);
  // The window reached by moving the drawing; the typed one stays as the starting window.
  const [view, setView] = useState<PlaneWindow>();
  const [shown, setShown] = useState<Trace>();
  const display = useStore((s) => s.systemDisplay);
  const engineStatus = useEngineStatus();
  const { state, solve } = useSolve("traceur");
  const inspector = useInspector(shown);

  const request = useMemo<Input>(
    () => (view ? { ...input, xmin: written(view.x[0]), xmax: written(view.x[1]), ymin: written(view.y[0]), ymax: written(view.y[1]) } : input),
    [input, view],
  );
  // The drawing follows what is typed; the last valid one stays while typing.
  useEffect(() => {
    if (engineStatus !== "ready") return;
    const timer = window.setTimeout(() => void solve(request), 250);
    return () => window.clearTimeout(timer);
  }, [request, engineStatus, solve]);
  useEffect(() => {
    if (state.status === "done") setShown(state.trace);
  }, [state]);

  const change = (patch: Partial<Input>) => {
    // Typing a new window leaves the one reached with the pointer.
    if (BOUNDS.some((key) => key in patch)) setView(undefined);
    setInput({ ...input, ...patch });
  };
  const drawing = shown?.summary.plot as Drawing | undefined;

  const form = (
    <div className={styles.inputColumn}>
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>{t("tc.input.functions")}</span>
        {input.functions.map((f, i) => (
          <ExpressionField
            key={i}
            variables={["x"]}
            value={f}
            prefix={`f_${i + 1}(x) =`}
            placeholder={t("tc.input.placeholder")}
            label={t("tc.input.function", { index: i + 1 })}
            onChange={(next) => change({ functions: input.functions.map((old, j) => (j === i ? next : old)) })}
            actions={
              input.functions.length > 1 ? (
                <IconButton size="s" label={t("tc.input.remove", { index: i + 1 })} onClick={() => change({ functions: input.functions.filter((_, j) => j !== i) })}>
                  <X />
                </IconButton>
              ) : undefined
            }
          />
        ))}
        {input.functions.length < MOST && (
          <div className={styles.inputRow}>
            <Button variant="ghost" icon={<Plus />} onClick={() => change({ functions: [...input.functions, ""] })}>
              {t("tc.input.add")}
            </Button>
          </div>
        )}
      </div>
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>{t("tc.input.window")}</span>
        {[BOUNDS.slice(0, 2), BOUNDS.slice(2)].map((pair) => (
          <div key={pair[0]} className={styles.inputRow}>
            {pair.map((key) => (
              <Field key={key} label={t(`tc.input.${key}`)}>
                <TextField
                  mono
                  value={input[key]}
                  invalid={state.status === "invalid" && state.field === key}
                  aria-label={t(`tc.input.${key}`)}
                  placeholder={key.startsWith("y") ? t("tc.input.auto.placeholder") : undefined}
                  onChange={(next) => change({ [key]: next })}
                />
              </Field>
            ))}
          </div>
        ))}
        <span className={styles.inputLabel}>{t("tc.input.auto")}</span>
      </div>
      {state.status === "invalid" && (
        <span className={styles.inputError} role="alert">
          <NoteText noteKey={state.messageKey} params={state.params} />
        </span>
      )}
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>{t("tc.input.examples")}</span>
        <div className={visual.examples}>
          {examples.map((example) => (
            <button
              key={example.id}
              type="button"
              className={styles.exampleItem}
              onClick={() => {
                setView(undefined);
                setInput(example.input);
              }}
            >
              {example.name}
            </button>
          ))}
        </div>
      </div>
    </div>
  );

  let output;
  if (!shown || !drawing) {
    output =
      engineStatus === "loading" ? (
        <div className={styles.engineWait} data-testid="engine-wait">
          <p>{t("page.engine.loading")}</p>
          <Progress label={t("page.engine.loading")} />
          <Skeleton lines={4} />
        </div>
      ) : (
        <EmptyState title={t("page.empty.title")}>{t("page.empty.hint")}</EmptyState>
      );
  } else {
    output = (
      <div className={visual.visual}>
        <Pinned>
        <PlaneChart
          title={t(drawing.titleKey)}
          window={drawing.window}
          xLabel={drawing.xLabel}
          yLabel={drawing.yLabel}
          curves={drawing.curves}
          points={drawing.points}
          onPointClick={inspector.context.onValue}
          onViewChange={setView}
          onViewReset={() => setView(undefined)}
          readout
        />
        </Pinned>
        <span className={styles.inputLabel}>{t("tc.view.hint")}</span>
        <div className={visual.readout}>
          <TraceContext.Provider value={{ trace: shown, display, ...inspector.context }}>
            <Explanation trace={shown} outline={false} />
          </TraceContext.Provider>
        </div>
      </div>
    );
  }

  return (
    <>
      <PageHeader page={page} mode="explanation" onModeChange={() => undefined} />
      <PageBody page={page} input={form} output={output} overlay={inspector.element} />
    </>
  );
}

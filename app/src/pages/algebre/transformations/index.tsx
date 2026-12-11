// Transformations linéaires: a `visual` page. The matrix moves the grid and the unit square
// (or cube); the engine says what to read in it (determinant, kept directions) and gives the
// numbers; this page only places shapes on the drawing.
import { Pause, Play } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import examples from "../../../../content/fr/examples/transformations.json";
import { Button } from "../../../components/Button";
import { Scene, type ScenePolygon, type SceneSegment } from "../../../components/charts/Scene";
import { Segmented, Switch } from "../../../components/Choice";
import { EmptyState, Progress, Skeleton } from "../../../components/Feedback";
import { Slider } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import type { Trace } from "../../../engine/protocol";
import { t } from "../../../i18n";
import { formatNumber } from "../../../i18n/format";
import { PageBody, PageHeader } from "../../../shell/PageScaffold";
import { useStore } from "../../../state/store";
import { TraceContext } from "../../../trace/context";
import { Explanation } from "../../../trace/Explanation";
import { useInspector } from "../../../trace/InspectorHost";
import { NoteText } from "../../../trace/RichText";
import styles from "../../../trace/Trace.module.css";
import { MatrixField } from "../../MatrixField";
import { usePageState } from "../../usePageState";
import { useEngineStatus, useSolve } from "../../useSolve";
import visual from "../../Visual.module.css";

type Dimension = "2" | "3";
interface Input {
  dimension: 2 | 3;
  matrix: string[][];
}
interface Drawing {
  dimension: 2 | 3;
  matrix: number[][];
  directions: { value: number; vector: number[] }[];
}

const START: Input = { dimension: 2, matrix: [["1", "1"], ["0", "1"]] };
const IDENTITY: Record<Dimension, string[][]> = {
  "2": [["1", "0"], ["0", "1"]],
  "3": [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
};
const SUBSCRIPTS = ["₁", "₂", "₃"];
const DURATION = 1600;

type Vector = number[];
const apply = (matrix: number[][], v: Vector): Vector => matrix.map((row) => row.reduce((sum, a, j) => sum + a * (v[j] ?? 0), 0));
/** The map at a moment of the animation: from the identity (0) to the matrix (1). */
const between = (matrix: number[][], progress: number): number[][] => matrix.map((row, i) => row.map((a, j) => (1 - progress) * (i === j ? 1 : 0) + progress * a));
const unit = (n: number, j: number): Vector => Array.from({ length: n }, (_, i) => (i === j ? 1 : 0));
const scaled = (v: Vector, k: number): Vector => v.map((x) => x * k);
const sum = (a: Vector, b: Vector): Vector => a.map((x, i) => x + (b[i] ?? 0));

/** Corners of the unit square or cube, and its edges and faces as lists of corner indices. */
function unitShape(n: 2 | 3) {
  if (n === 2) return { corners: [[0, 0], [1, 0], [1, 1], [0, 1]], edges: [[0, 1], [1, 2], [2, 3], [3, 0]], faces: [[0, 1, 2, 3]] };
  const corners = [0, 1, 2, 3, 4, 5, 6, 7].map((k) => [k & 1, (k >> 1) & 1, (k >> 2) & 1]);
  const edges = [[0, 1], [0, 2], [0, 4], [1, 3], [1, 5], [2, 3], [2, 6], [3, 7], [4, 5], [4, 6], [5, 7], [6, 7]];
  const faces = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]];
  return { corners, edges, faces };
}

function shapes(drawing: Drawing, progress: number, options: { grid: boolean; directions: boolean; combination: number[] | undefined }, extent: number) {
  const n = drawing.dimension;
  const moving = between(drawing.matrix, progress);
  const segments: SceneSegment[] = [];
  const polygons: ScenePolygon[] = [];
  const reach = Math.ceil(extent);

  if (options.grid) {
    // The grid of the plane (in space: of the floor), carried by the map.
    for (let k = -reach; k <= reach; k++) {
      const pad = (x: number, y: number): Vector => (n === 2 ? [x, y] : [x, y, 0]);
      segments.push({ from: apply(moving, pad(k, -reach)), to: apply(moving, pad(k, reach)), tone: "grid" });
      segments.push({ from: apply(moving, pad(-reach, k)), to: apply(moving, pad(reach, k)), tone: "grid" });
    }
  }
  for (let j = 0; j < n; j++) segments.push({ from: scaled(unit(n, j), -extent), to: scaled(unit(n, j), extent), tone: "axis" });

  if (options.directions) {
    for (const direction of drawing.directions) {
      const length = Math.hypot(...direction.vector) || 1;
      const along = scaled(direction.vector, (extent * 1.2) / length);
      segments.push({ from: scaled(along, -1), to: along, tone: "direction", dashed: true });
    }
  }

  if (options.combination) {
    // The columns of the matrix, each multiplied by its coefficient and placed end to end.
    let tip: Vector = unit(n, 0).map(() => 0);
    options.combination.slice(0, n).forEach((coefficient, j) => {
      const next = sum(tip, scaled(apply(drawing.matrix, unit(n, j)), coefficient));
      segments.push({ from: tip, to: next, tone: "path", arrow: true, label: `c${SUBSCRIPTS[j]}` });
      tip = next;
    });
    segments.push({ from: tip.map(() => 0), to: tip, tone: "result", arrow: true, bold: true });
    return { segments, polygons };
  }

  const shape = unitShape(n);
  const after = shape.corners.map((corner) => apply(moving, corner));
  for (const face of shape.faces) polygons.push({ points: face.map((k) => after[k] ?? []), tone: "after" });
  for (const [a, b] of shape.edges) {
    segments.push({ from: shape.corners[a ?? 0] ?? [], to: shape.corners[b ?? 0] ?? [], tone: "before", dashed: true });
    segments.push({ from: after[a ?? 0] ?? [], to: after[b ?? 0] ?? [], tone: "after" });
  }
  for (let j = 0; j < n; j++) {
    segments.push({ from: unit(n, j).map(() => 0), to: apply(moving, unit(n, j)), tone: "after", arrow: true, bold: true, label: `f(e${SUBSCRIPTS[j]})` });
  }
  return { segments, polygons };
}

/** How far the drawing reaches once transformed, so that the scale does not jump during the animation. */
function extentOf(drawing: Drawing): number {
  const corners = unitShape(drawing.dimension).corners.map((corner) => apply(drawing.matrix, corner));
  const farthest = Math.max(1, ...corners.flat().map(Math.abs));
  return Math.min(8, Math.max(2.5, farthest * 1.25));
}

export default function TransformationsPage({ page }: { page: PageEntry }) {
  const [input, setInput] = usePageState<Input>("transformations", START);
  const [shown, setShown] = useState<Trace>();
  const [progress, setProgress] = useState(1);
  const [playing, setPlaying] = useState(false);
  const [grid, setGrid] = useState(true);
  const [directions, setDirections] = useState(true);
  const [combining, setCombining] = useState(false);
  const [coefficients, setCoefficients] = useState([1, 1, 1]);
  const display = useStore((s) => s.systemDisplay);
  const engineStatus = useEngineStatus();
  const { state, solve } = useSolve("transformations");
  const inspector = useInspector(shown);
  const frame = useRef<number | undefined>(undefined);

  // The drawing follows the matrix as it is typed; the last valid one stays while typing.
  useEffect(() => {
    if (engineStatus !== "ready") return;
    const timer = window.setTimeout(() => void solve(input), 200);
    return () => window.clearTimeout(timer);
  }, [input, engineStatus, solve]);
  useEffect(() => {
    if (state.status === "done") setShown(state.trace);
  }, [state]);

  const play = useCallback(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setProgress(1);
      return;
    }
    setPlaying(true);
    const started = performance.now();
    const tick = (now: number) => {
      const linear = Math.min(1, (now - started) / DURATION);
      setProgress(linear * linear * (3 - 2 * linear));
      if (linear < 1) frame.current = requestAnimationFrame(tick);
      else setPlaying(false);
    };
    frame.current = requestAnimationFrame(tick);
  }, []);
  const stop = useCallback(() => {
    if (frame.current !== undefined) cancelAnimationFrame(frame.current);
    setPlaying(false);
  }, []);
  useEffect(() => stop, [stop]);

  const drawing = shown?.summary as unknown as Drawing | undefined;
  const scene = useMemo(() => {
    if (!drawing) return undefined;
    const extent = extentOf(drawing);
    return { extent, ...shapes(drawing, progress, { grid, directions, combination: combining ? coefficients : undefined }, extent) };
  }, [drawing, progress, grid, directions, combining, coefficients]);
  const combined = drawing && combining ? coefficients.slice(0, drawing.dimension).reduce<number[]>((total, k, j) => sum(total, scaled(apply(drawing.matrix, unit(drawing.dimension, j)), k)), unit(drawing.dimension, 0).map(() => 0)) : undefined;

  const form = (
    <div className={styles.inputColumn}>
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>{t("transformations.input.dimension")}</span>
        <div className={styles.inputRow}>
          <Segmented<Dimension>
            label={t("transformations.input.dimension")}
            value={String(input.dimension) as Dimension}
            onChange={(next) => setInput({ dimension: Number(next) as 2 | 3, matrix: IDENTITY[next] })}
            options={[
              { value: "2", label: t("transformations.input.plane") },
              { value: "3", label: t("transformations.input.space") },
            ]}
          />
        </div>
      </div>
      <MatrixField field="matrix" label={t("transformations.input.matrix")} value={input.matrix} onChange={(matrix) => setInput({ ...input, matrix })} resizable={false} invalidField={state.status === "invalid" ? state.field : undefined} />
      {state.status === "invalid" && (
        <span className={styles.inputError} role="alert">
          <NoteText noteKey={state.messageKey} params={state.params} />
        </span>
      )}
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>{t("transformations.input.examples")}</span>
        <div className={visual.examples}>
          {examples
            .filter((example) => example.input.dimension === input.dimension)
            .map((example) => (
              <button key={example.id} type="button" className={styles.exampleItem} onClick={() => { setInput(example.input as Input); play(); }}>
                {example.name}
              </button>
            ))}
        </div>
      </div>
      <div className={styles.inputGroup}>
        <Switch checked={grid} onChange={setGrid} label={t("transformations.view.grid")} />
        <Switch checked={directions} onChange={setDirections} label={t("transformations.view.directions")} />
        <Switch checked={combining} onChange={setCombining} label={t("transformations.view.combination")} />
      </div>
      {combining && (
        <div className={visual.sliders}>
          {coefficients.slice(0, input.dimension).map((value, j) => (
            <label key={j} className={visual.sliderRow}>
              <span>{`c${SUBSCRIPTS[j]}`}</span>
              <Slider label={t("transformations.view.coefficient", { index: j + 1 })} value={value} min={-2} max={2} step={0.25} onChange={(next) => setCoefficients(coefficients.map((c, i) => (i === j ? next : c)))} />
              <span>{formatNumber(value)}</span>
            </label>
          ))}
          {combined && (
            <span data-testid="combination">
              {t("transformations.view.result")} : ({combined.map((x) => formatNumber(x)).join(" ; ")})
            </span>
          )}
        </div>
      )}
    </div>
  );

  let output;
  if (!drawing || !scene || !shown) {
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
    const space = drawing.dimension === 2 ? "plane" : "space";
    output = (
      <div className={visual.visual}>
        <Scene dimension={drawing.dimension} extent={scene.extent} segments={scene.segments} polygons={scene.polygons} title={t(`transformations.view.title.${space}`)} hint={t("transformations.view.rotate")} resetLabel={t("transformations.view.reset")} />
        <div className={visual.controls}>
          <Button icon={playing ? <Pause /> : <Play />} onClick={playing ? stop : play} disabled={combining} data-testid="animate" data-playing={playing || undefined}>
            {t("transformations.view.animate")}
          </Button>
          <div className={visual.progress}>
            <Slider label={t("transformations.view.progress")} value={progress} min={0} max={1} step={0.01} onChange={(next) => { stop(); setProgress(next); }} />
          </div>
          <div className={visual.legend}>
            <span className={visual.legendItem}>
              <span className={visual.swatch} data-tone="before" />
              {t("transformations.legend.before")}
            </span>
            <span className={visual.legendItem}>
              <span className={visual.swatch} data-tone="after" />
              {t("transformations.legend.after")}
            </span>
            {directions && drawing.directions.length > 0 && (
              <span className={visual.legendItem}>
                <span className={visual.swatch} data-tone="direction" />
                {t("transformations.legend.directions")}
              </span>
            )}
          </div>
        </div>
        <div className={visual.readout}>
          <TraceContext.Provider value={{ trace: shown, display, ...inspector.context }}>
            <Explanation trace={shown} />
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

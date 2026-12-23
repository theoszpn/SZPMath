// Transformations linéaires: a `visual` page. The matrix moves the grid and the unit square
// (or cube); the engine says what to read in it (determinant, kept directions) and gives the
// numbers; this page only places shapes on the drawing. Each basis vector has one colour, on
// the drawing and on its column of the matrix.
import { FlipHorizontal2, Pause, Play, RotateCcw } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import examples from "../../../../content/fr/examples/transformations.json";
import { Button } from "../../../components/Button";
import { reducedMotion, Scene, type SceneGrid, type SceneHandle, type SceneLabel, type ScenePolygon, type SceneSegment, type SceneTone } from "../../../components/charts/Scene";
import { Segmented, Switch } from "../../../components/Choice";
import { EmptyState, Progress, Skeleton } from "../../../components/Feedback";
import { Slider } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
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
  determinant: { latex: string; value: number };
  directions: { value: number; vector: number[] }[];
}

const START: Input = { dimension: 2, matrix: [["1", "1"], ["0", "1"]] };
const IDENTITY: Record<Dimension, string[][]> = {
  "2": [["1", "0"], ["0", "1"]],
  "3": [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
};
const SUBSCRIPTS = ["₁", "₂", "₃"];
/** The colour of each basis vector, of its image and of its column of the matrix. */
const TONES = ["basis-1", "basis-2", "basis-3"] as const satisfies readonly SceneTone[];
const DURATION = 1800;
/** A dragged vector lands on halves, and a coefficient set by dragging stays within these bounds. */
const SNAP = 0.5;
const LIMIT = 8;

type Vector = number[];
const apply = (matrix: number[][], v: Vector): Vector => matrix.map((row) => row.reduce((sum, a, j) => sum + a * (v[j] ?? 0), 0));
/** The map at a moment of the animation: from the identity (0) to the matrix (1). */
const between = (matrix: number[][], progress: number): number[][] => matrix.map((row, i) => row.map((a, j) => (1 - progress) * (i === j ? 1 : 0) + progress * a));
const unit = (n: number, j: number): Vector => Array.from({ length: n }, (_, i) => (i === j ? 1 : 0));
const scaled = (v: Vector, k: number): Vector => v.map((x) => x * k);
const sum = (a: Vector, b: Vector): Vector => a.map((x, i) => x + (b[i] ?? 0));
const ease = (time: number) => (time < 0.5 ? 4 * time ** 3 : 1 - (-2 * time + 2) ** 3 / 2);
const same = (a: number[][] | undefined, b: number[][]) => a !== undefined && a.length === b.length && a.every((row, i) => row.every((x, j) => x === b[i]?.[j]));
/** A multiple of one half as it is typed in the matrix. */
const entryText = (value: number) => (Number.isInteger(value) ? String(value) : `${value * 2}/2`);

/** Which way the drawn square or cube is turned: negative once the map has flipped it. Screen geometry only: the determinant shown comes from the engine. */
function turn(columns: Vector[]): number {
  const [a = [], b = [], c = []] = columns;
  const cross = (u: Vector, v: Vector, i: number, j: number) => (u[i] ?? 0) * (v[j] ?? 0) - (u[j] ?? 0) * (v[i] ?? 0);
  if (columns.length === 2) return cross(a, b, 0, 1);
  return (a[0] ?? 0) * cross(b, c, 1, 2) - (a[1] ?? 0) * cross(b, c, 0, 2) + (a[2] ?? 0) * cross(b, c, 0, 1);
}

/** Corners of the unit square or cube, and its edges and faces as lists of corner indices. */
function unitShape(n: 2 | 3) {
  if (n === 2) return { corners: [[0, 0], [1, 0], [1, 1], [0, 1]], edges: [[0, 1], [1, 2], [2, 3], [3, 0]], faces: [[0, 1, 2, 3]] };
  const corners = [0, 1, 2, 3, 4, 5, 6, 7].map((k) => [k & 1, (k >> 1) & 1, (k >> 2) & 1]);
  const edges = [[0, 1], [0, 2], [0, 4], [1, 3], [1, 5], [2, 3], [2, 6], [3, 7], [4, 5], [4, 6], [5, 7], [6, 7]];
  const faces = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]];
  return { corners, edges, faces };
}

interface Options {
  grid: boolean;
  /** The kept directions to draw (none while the drawing is ahead of the engine). */
  directions: Drawing["directions"];
  combination: number[] | undefined;
}

function shapes(n: 2 | 3, matrix: number[][], progress: number, options: Options, extent: number) {
  const moving = options.combination ? matrix : between(matrix, progress);
  const columns = TONES.slice(0, n).map((_, j) => apply(moving, unit(n, j)));
  const origin = unit(n, 0).map(() => 0);
  const segments: SceneSegment[] = [];
  const polygons: ScenePolygon[] = [];
  const grids: SceneGrid[] = [];

  // The grid of the plane (in space: of the floor), before the map and carried by it.
  if (options.grid) {
    grids.push({ columns: [unit(n, 0), unit(n, 1)], tone: "before" });
    grids.push({ columns: columns.slice(0, 2), tone: "after" });
  }
  // The axes: in the plane the grid already draws them.
  const far = n === 2 ? extent * 4 : extent;
  if (n === 3 || !options.grid) for (let j = 0; j < n; j++) segments.push({ from: scaled(unit(n, j), -far), to: scaled(unit(n, j), far), tone: "axis", thin: n === 3 });

  for (const direction of options.directions) {
    const length = Math.hypot(...direction.vector) || 1;
    const along = scaled(direction.vector, (extent * (n === 2 ? 4 : 1.2)) / length);
    segments.push({ from: scaled(along, -1), to: along, tone: "direction", dashed: true });
  }

  if (options.combination) {
    // The columns of the matrix, each multiplied by its coefficient and placed end to end.
    columns.forEach((column, j) => segments.push({ from: origin, to: column, tone: TONES[j] ?? "shape", arrow: true, thin: true }));
    let tip = origin;
    options.combination.slice(0, n).forEach((coefficient, j) => {
      const next = sum(tip, scaled(columns[j] ?? origin, coefficient));
      segments.push({ from: tip, to: next, tone: TONES[j] ?? "shape", arrow: true, bold: true, label: `c${SUBSCRIPTS[j]}` });
      tip = next;
    });
    segments.push({ from: origin, to: tip, tone: "result", arrow: true, bold: true });
    return { segments, polygons, grids, columns, centre: tip };
  }

  const shape = unitShape(n);
  const after = shape.corners.map((corner) => apply(moving, corner));
  const tone = turn(columns) < -1e-9 ? "flipped" : "area";
  for (const face of shape.faces) polygons.push({ points: face.map((k) => after[k] ?? []), tone });
  for (const [a, b] of shape.edges) {
    segments.push({ from: shape.corners[a ?? 0] ?? [], to: shape.corners[b ?? 0] ?? [], tone: "ghost", dashed: true, thin: true });
    segments.push({ from: after[a ?? 0] ?? [], to: after[b ?? 0] ?? [], tone: "shape" });
  }
  columns.forEach((column, j) => segments.push({ from: origin, to: column, tone: TONES[j] ?? "shape", arrow: true, bold: true, label: `f(e${SUBSCRIPTS[j]})` }));
  return { segments, polygons, grids, columns, centre: apply(moving, unit(n, 0).map(() => 0.5)) };
}

/** How far the drawing reaches once transformed, so that the scale does not jump during the animation. */
function extentOf(n: 2 | 3, matrix: number[][], combination: number[] | undefined): number {
  const points = unitShape(n).corners.map((corner) => apply(matrix, corner));
  if (combination) {
    let tip = unit(n, 0).map(() => 0);
    combination.slice(0, n).forEach((coefficient, j) => points.push((tip = sum(tip, scaled(apply(matrix, unit(n, j)), coefficient)))));
  }
  const farthest = Math.max(1, ...points.flat().map(Math.abs));
  return Math.min(LIMIT + 1, Math.max(2.2, farthest * 1.25));
}

export default function TransformationsPage({ page }: { page: PageEntry }) {
  const [input, setInput] = usePageState<Input>("transformations", START);
  const [shown, setShown] = useState<Trace>();
  // Where the animation is, from 0 (the identity) to 1 (the matrix), before easing.
  const [time, setTime] = useState(1);
  const [playing, setPlaying] = useState(false);
  const [autoplays, setAutoplays] = useState(0);
  // The matrix set by dragging a vector, drawn at once while the engine catches up.
  const [live, setLive] = useState<number[][]>();
  const [grid, setGrid] = useState(true);
  const [directions, setDirections] = useState(true);
  const [combining, setCombining] = useState(false);
  const [coefficients, setCoefficients] = useState([1, 1, 1]);
  const display = useStore((s) => s.systemDisplay);
  const engineStatus = useEngineStatus();
  const { state, solve } = useSolve("transformations");
  const inspector = useInspector(shown);
  const frame = useRef<number | undefined>(undefined);
  const clock = useRef(1);
  const drawn = useRef<string | undefined>(undefined);
  const byHand = useRef(false);

  // The drawing follows the matrix as it is typed; the last valid one stays while typing.
  useEffect(() => {
    if (engineStatus !== "ready") return;
    const timer = window.setTimeout(() => void solve(input), 200);
    return () => window.clearTimeout(timer);
  }, [input, engineStatus, solve]);

  const stop = useCallback(() => {
    if (frame.current !== undefined) cancelAnimationFrame(frame.current);
    frame.current = undefined;
    setPlaying(false);
  }, []);
  const seek = useCallback((next: number) => {
    clock.current = next;
    setTime(next);
  }, []);
  const play = useCallback(
    (from: number) => {
      stop();
      if (reducedMotion()) return seek(1);
      seek(from);
      setPlaying(true);
      const started = performance.now() - from * DURATION;
      const tick = (now: number) => {
        const next = Math.min(1, (now - started) / DURATION);
        seek(next);
        if (next < 1) frame.current = requestAnimationFrame(tick);
        else stop();
      };
      frame.current = requestAnimationFrame(tick);
    },
    [seek, stop],
  );
  useEffect(() => stop, [stop]);

  // A new matrix plays its animation, unless it was set by dragging: the drawing is already there.
  useEffect(() => {
    if (state.status !== "done") return;
    const next = state.trace.summary as unknown as Drawing;
    setShown(state.trace);
    setLive((current) => (same(current, next.matrix) ? undefined : current));
    const key = JSON.stringify(next.matrix);
    if (key === drawn.current) return;
    drawn.current = key;
    if (byHand.current) return;
    setAutoplays((count) => count + 1);
    play(0);
  }, [state, play]);

  /** A change of the matrix from the form: the next drawing is animated. */
  const change = (next: Input) => {
    byHand.current = false;
    drawn.current = undefined;
    setLive(undefined);
    setInput(next);
  };

  const drawing = shown?.summary as unknown as Drawing | undefined;
  const matrix = live ?? drawing?.matrix;
  const n = drawing?.dimension;
  const combination = combining ? coefficients : undefined;
  const scene = useMemo(() => {
    if (!drawing || !matrix || !n) return undefined;
    const extent = extentOf(n, matrix, combination);
    return { extent, ...shapes(n, matrix, ease(time), { grid, directions: directions && !live ? drawing.directions : [], combination }, extent) };
  }, [drawing, matrix, n, time, grid, directions, combining, coefficients, live]);

  /** A vector dragged on the drawing: its tip lands on the nearest half, and its column of the matrix follows. */
  const moveColumn = (id: string, point: number[]) => {
    const j = Number(id);
    if (!matrix) return;
    const tip = point.map((x) => Math.max(-LIMIT, Math.min(LIMIT, Math.round(x / SNAP) * SNAP)));
    if (tip.every((x, i) => x === matrix[i]?.[j])) return;
    byHand.current = true;
    stop();
    seek(1);
    setLive(matrix.map((row, i) => row.map((x, c) => (c === j ? (tip[i] ?? x) : x))));
    setInput({ ...input, matrix: input.matrix.map((row, i) => row.map((cell, c) => (c === j ? entryText(tip[i] ?? 0) : cell))) });
  };

  const combined = combining ? scene?.centre : undefined;

  const form = (
    <div className={styles.inputColumn}>
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>{t("transformations.input.dimension")}</span>
        <div className={styles.inputRow}>
          <Segmented<Dimension>
            label={t("transformations.input.dimension")}
            value={String(input.dimension) as Dimension}
            onChange={(next) => change({ dimension: Number(next) as 2 | 3, matrix: IDENTITY[next] })}
            options={[
              { value: "2", label: t("transformations.input.plane") },
              { value: "3", label: t("transformations.input.space") },
            ]}
          />
        </div>
      </div>
      <MatrixField field="matrix" label={t("transformations.input.matrix")} value={input.matrix}
        onChange={(next) => change({ ...input, matrix: next })}
        colHeads={TONES.slice(0, input.dimension).map((_, j) => `f(e_${j + 1})`)}
        colTones={TONES.slice(0, input.dimension)}
        resizable={false} invalidField={state.status === "invalid" ? state.field : undefined} />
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
              <button key={example.id} type="button" className={`${styles.exampleItem} ${styles.exampleChoice}`} onClick={() => change(example.input as Input)}>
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
              <span data-tone={TONES[j]}>{`c${SUBSCRIPTS[j]}`}</span>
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
  if (!drawing || !scene || !shown || !n) {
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
    const space = n === 2 ? "plane" : "space";
    const settled = time >= 1 && !live;
    const flipped = drawing.determinant.value < 0;
    // Written inside the image of the unit square or cube: its area or volume, the determinant up to its sign.
    const measure = <InlineMath latex={`\\displaystyle \\text{${t(`transformations.view.measure.${space}`)}} = ${flipped ? `\\left|${drawing.determinant.latex}\\right|` : drawing.determinant.latex}`} />;
    // The area is written inside the square; in space the cube is too crowded, the volume goes in the corner.
    const labels: SceneLabel[] = combining || n === 3 ? [] : [{ at: scene.centre, hidden: !settled, content: measure }];
    const badge = settled && !combining && (n === 3 || flipped) && (
      <>
        {n === 3 && measure}
        {flipped && (
          <span className={visual.flipped} data-testid="flipped">
            <FlipHorizontal2 aria-hidden />
            {t("transformations.view.flipped")}
          </span>
        )}
      </>
    );
    const handles: SceneHandle[] =
      n === 2 && !combining && time >= 1
        ? scene.columns.map((column, j) => ({
            id: String(j),
            at: column,
            tone: TONES[j] ?? "shape",
            label: t("transformations.view.handle", { index: j + 1 }),
            valueText: `(${column.map((x) => formatNumber(x)).join(" ; ")})`,
          }))
        : [];
    const ended = time >= 1;
    const action = playing ? "pause" : ended ? "replay" : "play";
    const ActionIcon = { pause: Pause, replay: RotateCcw, play: Play }[action];
    output = (
      <div className={visual.visual} data-testid="visual" data-autoplays={autoplays}>
        <Scene
          dimension={n}
          extent={scene.extent}
          segments={scene.segments}
          polygons={scene.polygons}
          grids={scene.grids}
          labels={labels}
          corner={badge}
          handles={handles}
          onHandleMove={moveColumn}
          handleStep={SNAP}
          title={t(`transformations.view.title.${space}`)}
          hint={t(n === 2 ? "transformations.view.drag" : "transformations.view.rotate")}
          resetLabel={t("transformations.view.reset")}
        />
        <div className={visual.controls}>
          <Button icon={<ActionIcon />} onClick={() => (playing ? stop() : play(ended ? 0 : clock.current))} disabled={combining} data-testid="animate" data-playing={playing || undefined}>
            {t(`transformations.view.${action}`)}
          </Button>
          <div className={visual.progress}>
            <Slider label={t("transformations.view.progress")} value={combining ? 1 : time} min={0} max={1} step={0.01} onChange={(next) => { stop(); seek(next); }} />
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
          <TraceContext.Provider value={{ trace: shown, display, columnTones: TONES.slice(0, n), ...inspector.context }}>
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

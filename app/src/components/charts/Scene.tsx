// A drawing of the plane or of space on a dark canvas (the same in both themes): grids,
// segments, arrows, filled faces, labels and handles, given in the coordinates of the
// mathematics. In 3D the view turns when dragged; in 2D a handle can be dragged or moved with
// the arrow keys. It draws what it is given: the page decides what the shapes are.
import { useEffect, useId, useRef, useState, type KeyboardEvent as ReactKeyboardEvent, type PointerEvent as ReactPointerEvent, type ReactNode } from "react";
import { cx } from "../cx";
import styles from "./Scene.module.css";

/** `basis-j` is the fixed colour of the j-th basis vector, shared with the matrix columns. */
export type SceneTone = "axis" | "ghost" | "shape" | "direction" | "result" | "basis-1" | "basis-2" | "basis-3";

export interface SceneSegment {
  from: number[];
  to: number[];
  tone: SceneTone;
  arrow?: boolean;
  dashed?: boolean;
  bold?: boolean;
  thin?: boolean;
  /** Short notation written at the end of the segment, e.g. `e₁`. */
  label?: string;
}

export interface ScenePolygon {
  points: number[][];
  /** `area`: the image of the unit shape; `flipped`: the same once orientation is reversed. */
  tone: "area" | "flipped";
}

/** The grid of the plane (in space: of the floor) carried by a map, given by the images of the basis vectors. */
export interface SceneGrid {
  columns: number[][];
  tone: "before" | "after";
}

/** Something written on the drawing at a point, e.g. the area inside the square. */
export interface SceneLabel {
  at: number[];
  content: ReactNode;
  hidden?: boolean;
}

/** A point of a 2D drawing the reader can move. */
export interface SceneHandle {
  id: string;
  at: number[];
  tone: SceneTone;
  /** Accessible name and the position read aloud. */
  label: string;
  valueText: string;
}

export interface SceneProps {
  dimension: 2 | 3;
  /** Half-width of what must stay visible, in units. */
  extent: number;
  segments: SceneSegment[];
  polygons?: ScenePolygon[];
  grids?: SceneGrid[];
  labels?: SceneLabel[];
  handles?: SceneHandle[];
  /** Written in the corner of the drawing, e.g. that the map reverses orientation. */
  corner?: ReactNode;
  /** Called while a handle is dragged or moved with the arrow keys, with the point asked for. */
  onHandleMove?: (id: string, point: number[]) => void;
  /** How far an arrow key moves a handle, in units. */
  handleStep?: number;
  /** Accessible name of the drawing. */
  title: string;
  /** Shown under the drawing: how to use it, and (3D) the label of the button that resets the view. */
  hint?: string;
  resetLabel?: string;
}

const START = { yaw: -0.65, pitch: 0.42 };
const ARROW = 10;
/** How far from a dashed line a name is written when the line passes where the name would be. */
const LABEL_CLEAR = 16;
const HANDLE = 7;
const HANDLE_REACH = 15;
const GRID_LINES = 24;
const SETTLE = 320;

type Screen = [number, number, number];

export const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function useSize(): [React.RefObject<HTMLDivElement | null>, { width: number; height: number }] {
  const ref = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ width: 0, height: 0 });
  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => {
      if (entry) setSize({ width: entry.contentRect.width, height: entry.contentRect.height });
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return [ref, size];
}

/** The value, reached smoothly when it changes; it stays put while `hold` is set. */
function useSettled(target: number, hold: boolean): number {
  const [value, setValue] = useState(target);
  const current = useRef(target);
  useEffect(() => {
    const from = current.current;
    if (hold || from === target) return;
    if (reducedMotion()) {
      current.current = target;
      setValue(target);
      return;
    }
    const started = performance.now();
    let frame = requestAnimationFrame(function tick(now) {
      const k = Math.min(1, (now - started) / SETTLE);
      current.current = from + (target - from) * (1 - (1 - k) ** 3);
      setValue(current.current);
      if (k < 1) frame = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(frame);
  }, [target, hold]);
  return value;
}

const add = (a: number[], b: number[], k: number) => a.map((x, i) => x + k * (b[i] ?? 0));

export function Scene({ dimension, extent, segments, polygons = [], grids = [], labels = [], handles = [], corner, onHandleMove, handleStep = 1, title, hint, resetLabel }: SceneProps) {
  const [frame, { width, height }] = useSize();
  const [view, setView] = useState(START);
  const [held, setHeld] = useState<string>();
  const turning = useRef<{ x: number; y: number } | undefined>(undefined);
  const svg = useRef<SVGSVGElement>(null);
  const hatch = useId();
  // The scale does not move under the pointer while a handle is dragged.
  const shownExtent = useSettled(extent, held !== undefined);
  const scale = Math.min(width, height) / (2 * shownExtent * (dimension === 3 ? 1.02 : 1.08) || 1) || 1;
  const camera = shownExtent * 7;
  const [cosYaw, sinYaw, cosPitch, sinPitch] = [Math.cos(view.yaw), Math.sin(view.yaw), Math.cos(view.pitch), Math.sin(view.pitch)];

  /** A point seen from the camera: to the right, upwards, and away (larger is farther). */
  const turned = (point: number[]): Screen => {
    const [x = 0, y = 0, z = 0] = point;
    if (dimension === 2) return [x, y, 0];
    const a = x * cosYaw - y * sinYaw;
    const b = x * sinYaw + y * cosYaw;
    return [a, b * sinPitch + z * cosPitch, b * cosPitch - z * sinPitch];
  };
  /** Screen position and depth of a point. */
  const project = (point: number[]): Screen => {
    const [right, up, away] = turned(point);
    const near = dimension === 3 ? camera / (camera + away) : 1;
    return [width / 2 + scale * right * near, height / 2 - scale * up * near, away];
  };

  const onPointerDown = (event: ReactPointerEvent<SVGSVGElement>) => {
    if (dimension !== 3) return;
    turning.current = { x: event.clientX, y: event.clientY };
    event.currentTarget.setPointerCapture(event.pointerId);
  };
  const onPointerMove = (event: ReactPointerEvent<SVGSVGElement>) => {
    const last = turning.current;
    if (!last) return;
    turning.current = { x: event.clientX, y: event.clientY };
    setView((current) => ({ yaw: current.yaw + (event.clientX - last.x) * 0.01, pitch: Math.max(-1.45, Math.min(1.45, current.pitch + (event.clientY - last.y) * 0.01)) }));
  };

  const dragHandle = (event: ReactPointerEvent<SVGGElement>, id: string) => {
    const box = svg.current?.getBoundingClientRect();
    if (held !== id || !box) return;
    // The handle stays inside the drawing.
    const x = Math.max(HANDLE, Math.min(width - HANDLE, event.clientX - box.left));
    const y = Math.max(HANDLE, Math.min(height - HANDLE, event.clientY - box.top));
    onHandleMove?.(id, [(x - width / 2) / scale, (height / 2 - y) / scale]);
  };
  const nudgeHandle = (event: ReactKeyboardEvent<SVGGElement>, handle: SceneHandle) => {
    const step = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[event.key];
    if (!step) return;
    event.preventDefault();
    onHandleMove?.(handle.id, add(handle.at, step, handleStep));
  };

  // How far the lines of a grid must go to cover the drawing.
  const lines = grids.flatMap((grid) => {
    const [u = [], v = []] = grid.columns;
    let reach = Math.ceil(shownExtent);
    if (dimension === 2) {
      const corner = Math.hypot(width, height) / (2 * scale);
      const [a = 0, c = 0] = u;
      const [b = 0, d = 0] = v;
      const area = Math.abs(a * d - b * c);
      reach = Math.min(GRID_LINES, Math.ceil(area > 1e-6 ? (corner * Math.hypot(a, b, c, d)) / area : corner));
    }
    const origin = u.map(() => 0);
    const drawn: { key: string; from: Screen; to: Screen; tone: SceneGrid["tone"]; main: boolean }[] = [];
    for (let k = -reach; k <= reach; k++) {
      drawn.push({ key: `${grid.tone}u${k}`, from: project(add(add(origin, u, k), v, -reach)), to: project(add(add(origin, u, k), v, reach)), tone: grid.tone, main: k === 0 });
      drawn.push({ key: `${grid.tone}v${k}`, from: project(add(add(origin, v, k), u, -reach)), to: project(add(add(origin, v, k), u, reach)), tone: grid.tone, main: k === 0 });
    }
    return drawn;
  });

  const faces = polygons.map((polygon, i) => {
    const points = polygon.points.map(project);
    // In space a face seen from the front is more opaque than one seen from the side.
    const [p = [0, 0, 0], q = [0, 0, 0], r = [0, 0, 0]] = polygon.points.map(turned);
    const [e, f] = [q.map((x, j) => x - (p[j] ?? 0)), r.map((x, j) => x - (p[j] ?? 0))];
    const normal = [(e[1] ?? 0) * (f[2] ?? 0) - (e[2] ?? 0) * (f[1] ?? 0), (e[2] ?? 0) * (f[0] ?? 0) - (e[0] ?? 0) * (f[2] ?? 0), (e[0] ?? 0) * (f[1] ?? 0) - (e[1] ?? 0) * (f[0] ?? 0)];
    const facing = dimension === 3 ? Math.abs(normal[2] ?? 0) / (Math.hypot(...normal) || 1) : 1;
    return { kind: "face" as const, key: `f${i}`, polygon, points, facing, depth: depth(points) };
  });
  const strokes = segments.map((segment, i) => {
    const [from, to] = [project(segment.from), project(segment.to)];
    return { kind: "stroke" as const, key: `s${i}`, segment, from, to, depth: depth([from, to]) };
  });
  // In the plane the faces lie under the lines; in space the farthest shape is drawn first.
  const shapes = dimension === 3 ? [...faces, ...strokes].sort((a, b) => b.depth - a.depth) : [...faces, ...strokes];

  return (
    <div className={styles.scene}>
      <div ref={frame} className={styles.frame}>
        {width > 0 && (
          <svg
            ref={svg}
            className={cx(styles.svg, dimension === 3 && styles.turnable)}
            viewBox={`0 0 ${width} ${height}`}
            // An image cannot hold controls: with handles, the drawing is a named group.
            role={handles.length > 0 ? "group" : "img"}
            aria-label={title}
            data-testid="scene"
            data-dimension={dimension}
            onPointerDown={onPointerDown}
            onPointerMove={onPointerMove}
            onPointerUp={() => (turning.current = undefined)}
            onPointerCancel={() => (turning.current = undefined)}
          >
            <defs>
              <pattern id={hatch} className={styles.hatch} width={ARROW} height={ARROW} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
                <line x1={0} y1={0} x2={0} y2={ARROW} />
              </pattern>
            </defs>
            {lines.map((line) => (
              <line key={line.key} className={cx(styles.grid, styles[`grid-${line.tone}`], line.main && styles.main)} data-grid={line.tone} x1={line.from[0]} y1={line.from[1]} x2={line.to[0]} y2={line.to[1]} />
            ))}
            {shapes.map((shape) => {
              if (shape.kind === "face") {
                const points = shape.points.map(([x, y]) => `${x},${y}`).join(" ");
                return (
                  <g key={shape.key} className={cx(styles.face, styles[`face-${shape.polygon.tone}`])} data-face={shape.polygon.tone}>
                    <polygon points={points} style={{ fillOpacity: 0.12 + 0.2 * shape.facing }} />
                    {shape.polygon.tone === "flipped" && <polygon points={points} fill={`url(#${hatch})`} />}
                  </g>
                );
              }
              const { segment, from, to } = shape;
              const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
              const [ux, uy] = length > 0 ? [(to[0] - from[0]) / length, (to[1] - from[1]) / length] : [0, 0];
              const head = segment.arrow && length > ARROW;
              return (
                <g key={shape.key} className={cx(styles.line, styles[`tone-${segment.tone}`], segment.bold && styles.bold, segment.thin && styles.thin, segment.dashed && styles.dashed)} data-tone={segment.tone}>
                  <line x1={from[0]} y1={from[1]} x2={to[0] - (head ? ux * ARROW * 0.8 : 0)} y2={to[1] - (head ? uy * ARROW * 0.8 : 0)} />
                  {head && <polygon className={styles.head} points={`${to[0]},${to[1]} ${to[0] - ux * ARROW - uy * ARROW * 0.42},${to[1] - uy * ARROW + ux * ARROW * 0.42} ${to[0] - ux * ARROW + uy * ARROW * 0.42},${to[1] - uy * ARROW - ux * ARROW * 0.42}`} />}
                </g>
              );
            })}
            {strokes.map(({ key, segment, from, to }) => {
              // Names are written last, over every shape.
              const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
              if (!segment.label || length === 0) return null;
              const [ux, uy] = [(to[0] - from[0]) / length, (to[1] - from[1]) / length];
              // A dashed line that goes on along the vector (a kept direction on its axis) would run through the name: it moves aside.
              const along = strokes.some((other) => {
                if (!other.segment.dashed || other.segment === segment) return false;
                const [dx, dy] = [other.to[0] - other.from[0], other.to[1] - other.from[1]];
                const span = Math.hypot(dx, dy) || 1;
                const apart = Math.abs((to[0] - other.from[0]) * dy - (to[1] - other.from[1]) * dx) / span;
                return Math.abs(ux * dy - uy * dx) / span < 0.2 && apart < LABEL_CLEAR;
              });
              const aside = along ? LABEL_CLEAR : 6;
              return (
                <text key={`n${key}`} className={cx(styles.label, styles[`tone-${segment.tone}`])} x={to[0] + ux * (along ? 10 : 22) - uy * aside} y={to[1] + uy * (along ? 10 : 22) + ux * aside} textAnchor={ux < -0.3 ? "end" : ux > 0.3 ? "start" : "middle"} dominantBaseline="middle">
                  {segment.label}
                </text>
              );
            })}
            {dimension === 2 &&
              handles.map((handle) => {
                const [x, y] = project(handle.at);
                return (
                  <g
                    key={handle.id}
                    className={cx(styles.handle, styles[`tone-${handle.tone}`])}
                    data-handle={handle.id}
                    data-held={held === handle.id || undefined}
                    role="slider"
                    tabIndex={0}
                    aria-label={handle.label}
                    aria-valuenow={handle.at[0]}
                    aria-valuetext={handle.valueText}
                    onPointerDown={(event) => {
                      event.stopPropagation();
                      event.currentTarget.setPointerCapture(event.pointerId);
                      event.currentTarget.focus();
                      setHeld(handle.id);
                    }}
                    onPointerMove={(event) => dragHandle(event, handle.id)}
                    onPointerUp={() => setHeld(undefined)}
                    onPointerCancel={() => setHeld(undefined)}
                    onKeyDown={(event) => nudgeHandle(event, handle)}
                  >
                    <circle className={styles.reach} cx={x} cy={y} r={HANDLE_REACH} />
                    <circle className={styles.knob} cx={x} cy={y} r={HANDLE} />
                  </g>
                );
              })}
          </svg>
        )}
        {width > 0 &&
          labels.map((label, i) => {
            const [x, y] = project(label.at);
            return (
              <div key={i} className={styles.note} data-hidden={label.hidden || undefined} data-testid="scene-label" style={{ left: x, top: y }}>
                {label.content}
              </div>
            );
          })}
        {corner && <div className={styles.corner} data-testid="scene-corner">{corner}</div>}
      </div>
      {hint && (
        <div className={styles.hint}>
          <span>{hint}</span>
          {dimension === 3 && resetLabel && (
            <button type="button" className={styles.reset} onClick={() => setView(START)}>
              {resetLabel}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

function depth(points: Screen[]): number {
  return points.reduce((sum, point) => sum + point[2], 0) / (points.length || 1);
}

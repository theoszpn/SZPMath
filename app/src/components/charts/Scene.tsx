// A drawing of the plane or of space: segments, arrows and filled faces, given in the
// coordinates of the mathematics. In 3D the view turns when dragged. It draws what it is
// given: the page decides what the shapes are.
import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import { cx } from "../cx";
import styles from "./Scene.module.css";

export type SceneTone = "grid" | "axis" | "before" | "after" | "direction" | "result" | "path";

export interface SceneSegment {
  from: number[];
  to: number[];
  tone: SceneTone;
  arrow?: boolean;
  dashed?: boolean;
  bold?: boolean;
  /** Short notation written at the end of the segment, e.g. `e₁`. */
  label?: string;
}

export interface ScenePolygon {
  points: number[][];
  tone: SceneTone;
}

export interface SceneProps {
  dimension: 2 | 3;
  /** Half-width of what must stay visible, in units. */
  extent: number;
  segments: SceneSegment[];
  polygons?: ScenePolygon[];
  /** Accessible name of the drawing. */
  title: string;
  /** Shown under a 3D drawing: how to turn the view, and the label of the reset button. */
  hint?: string;
  resetLabel?: string;
}

const START = { yaw: -0.65, pitch: 0.42 };
const ARROW = 9;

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

export function Scene({ dimension, extent, segments, polygons = [], title, hint, resetLabel }: SceneProps) {
  const [frame, { width, height }] = useSize();
  const [view, setView] = useState(START);
  const drag = useRef<{ x: number; y: number } | undefined>(undefined);
  const scale = Math.min(width, height) / (2 * extent * (dimension === 3 ? 1.3 : 1.08) || 1);
  const [cosYaw, sinYaw, cosPitch, sinPitch] = [Math.cos(view.yaw), Math.sin(view.yaw), Math.cos(view.pitch), Math.sin(view.pitch)];

  /** Screen position and depth (larger is farther) of a point. */
  const project = (point: number[]): [number, number, number] => {
    const [x = 0, y = 0, z = 0] = point;
    if (dimension === 2) return [width / 2 + scale * x, height / 2 - scale * y, 0];
    const a = x * cosYaw - y * sinYaw;
    const b = x * sinYaw + y * cosYaw;
    return [width / 2 + scale * a, height / 2 - scale * (b * sinPitch + z * cosPitch), b * cosPitch - z * sinPitch];
  };

  const onPointerDown = (event: ReactPointerEvent<SVGSVGElement>) => {
    if (dimension !== 3) return;
    drag.current = { x: event.clientX, y: event.clientY };
    event.currentTarget.setPointerCapture(event.pointerId);
  };
  const onPointerMove = (event: ReactPointerEvent<SVGSVGElement>) => {
    const last = drag.current;
    if (!last) return;
    drag.current = { x: event.clientX, y: event.clientY };
    setView((current) => ({ yaw: current.yaw + (event.clientX - last.x) * 0.01, pitch: Math.max(-1.45, Math.min(1.45, current.pitch + (event.clientY - last.y) * 0.01)) }));
  };

  const faces = polygons.map((polygon) => ({ polygon, points: polygon.points.map(project) })).sort((a, b) => depth(b.points) - depth(a.points));
  const lines = segments.map((segment) => ({ segment, from: project(segment.from), to: project(segment.to) })).sort((a, b) => depth([b.from, b.to]) - depth([a.from, a.to]));

  return (
    <div className={styles.scene}>
      <div ref={frame} className={styles.frame}>
        {width > 0 && (
          <svg
            className={cx(styles.svg, dimension === 3 && styles.turnable)}
            viewBox={`0 0 ${width} ${height}`}
            role="img"
            aria-label={title}
            data-testid="scene"
            data-dimension={dimension}
            onPointerDown={onPointerDown}
            onPointerMove={onPointerMove}
            onPointerUp={() => (drag.current = undefined)}
            onPointerCancel={() => (drag.current = undefined)}
          >
            {faces.map(({ polygon, points }, i) => (
              <polygon key={`f${i}`} className={cx(styles.face, styles[`face-${polygon.tone}`])} points={points.map(([x, y]) => `${x},${y}`).join(" ")} />
            ))}
            {lines.map(({ segment, from, to }, i) => {
              const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
              const [ux, uy] = length > 0 ? [(to[0] - from[0]) / length, (to[1] - from[1]) / length] : [0, 0];
              const head = segment.arrow && length > ARROW;
              return (
                <g key={`s${i}`} className={cx(styles.line, styles[`line-${segment.tone}`], segment.bold && styles.bold, segment.dashed && styles.dashed)} data-tone={segment.tone}>
                  <line x1={from[0]} y1={from[1]} x2={to[0] - (head ? ux * ARROW * 0.8 : 0)} y2={to[1] - (head ? uy * ARROW * 0.8 : 0)} />
                  {head && <polygon className={styles.head} points={`${to[0]},${to[1]} ${to[0] - ux * ARROW - uy * ARROW * 0.42},${to[1] - uy * ARROW + ux * ARROW * 0.42} ${to[0] - ux * ARROW + uy * ARROW * 0.42},${to[1] - uy * ARROW - ux * ARROW * 0.42}`} />}
                  {segment.label && (
                    <text className={styles.label} x={to[0] + ux * 10 - uy * 4} y={to[1] + uy * 10 + ux * 4} textAnchor={ux < -0.3 ? "end" : ux > 0.3 ? "start" : "middle"} dominantBaseline="middle">
                      {segment.label}
                    </text>
                  )}
                </g>
              );
            })}
          </svg>
        )}
      </div>
      {dimension === 3 && hint && (
        <div className={styles.hint}>
          <span>{hint}</span>
          {resetLabel && (
            <button type="button" className={styles.reset} onClick={() => setView(START)}>
              {resetLabel}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

function depth(points: [number, number, number][]): number {
  return points.reduce((sum, point) => sum + point[2], 0) / (points.length || 1);
}

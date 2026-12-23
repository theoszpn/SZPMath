// A drawing of the plane, from tokens: a shaded region, straight lines, level curves, arrows
// and named points. It draws what it is given and computes nothing but screen positions.
import { contours } from "d3-contour";
import { scaleLinear } from "d3-scale";
import { Minus, Plus, RotateCcw } from "lucide-react";
import { useEffect, useId, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { t } from "../../i18n";
import { formatNumber } from "../../i18n/format";
import { useStore } from "../../state/store";
import { IconButton } from "../Button";
import { InlineMath } from "../math/tex";
import styles from "./Charts.module.css";
import { labelSize, placeAlong, placeAround, type Box, type Placed } from "./placement";

const W = 560;
const H = 400;
const MARGIN = { top: 18, right: 18, bottom: 18, left: 18 };
/** Extra room on the left for the numbers of the y axis when the axis lies on the edge of the window (x never negative). */
const AXIS_ROOM = 30;
const HEAD = 7;

type Pair = [number, number];
export type PlaneWindow = { x: Pair; y: Pair };

/** How long after the last turn of the wheel the new window is reported. */
const SETTLE = 250;
const MAX_SPAN = 999;
const MIN_SPAN = 0.01;
/** Zoom per pixel of wheel travel, and per pixel of a pinch (sent as a wheel with Ctrl). */
const PER_PIXEL = 0.0015;
const PER_PINCH = 0.01;
const MAX_STEP = 0.2;
/** Pixels in one step of a wheel that counts in lines or pages. */
const WHEEL_UNIT = [1, 16, 400];

export interface PlaneChartProps {
  title: string;
  window: { x: Pair; y: Pair };
  /** Names of the axes; `x_1` is drawn with its index below the line. */
  xLabel: string;
  yLabel: string;
  /** The shaded polygon, and what it is called in the legend. */
  region?: Pair[];
  regionName?: string;
  /** The line `a x + b y = c`; `label` is drawn next to it, `latex` is its entry in the legend. */
  lines?: { a: number; b: number; c: number; role: "constraint" | "level" | "tangent" | "asymptote"; label?: string; latex?: string }[];
  /** Graphs of functions, already limited to the window; branches are never joined. */
  curves?: { branches: Pair[][]; role: "main" | "secondary" | "third" | "fourth"; latex?: string }[];
  /** Level curves of a function sampled on a grid of the window (row by row from the bottom). */
  contours?: { grid: { nx: number; ny: number; values: (number | null)[] }; levels: number[]; role: "constraint" | "level" }[];
  arrows?: { from: Pair; to: Pair; role: "gradient" | "path" }[];
  points?: { x: number; y: number; role: "vertex" | "optimum" | "point"; label?: string; value?: string }[];
  /** Called with the `value` of a point when it is clicked. */
  onPointClick?: (valueId: string) => void;
  /** Lets the reader pan and zoom. The new window is reported once the gesture ends, so that
   * the engine can sample the curves again; `reset` asks for the starting window. */
  onViewChange?: (window: PlaneWindow) => void;
  onViewReset?: () => void;
  /** Under the drawing, the abscissa under the pointer and the height of each curve there. */
  readout?: boolean;
}

/** The height of a sampled curve at `x`, between the two samples that surround it. */
function heightAt(branches: Pair[][], x: number): number | undefined {
  for (const branch of branches) {
    for (let i = 1; i < branch.length; i++) {
      const [x0, y0] = branch[i - 1]!;
      const [x1, y1] = branch[i]!;
      if (x >= x0 && x <= x1) return x1 === x0 ? y0 : y0 + ((x - x0) / (x1 - x0)) * (y1 - y0);
    }
  }
  return undefined;
}

/** The window scaled by `factor` about the point `at`, within sensible spans. */
function zoomed(view: PlaneWindow, factor: number, at: Pair): PlaneWindow {
  const axis = ([lo, hi]: Pair, centre: number): Pair => {
    const span = Math.min(MAX_SPAN, Math.max(MIN_SPAN, (hi - lo) * factor));
    const share = (centre - lo) / (hi - lo);
    return [centre - share * span, centre + (1 - share) * span];
  };
  return { x: axis(view.x, at[0]), y: axis(view.y, at[1]) };
}

const sameWindow = (a: PlaneWindow, b: PlaneWindow): boolean =>
  (["x", "y"] as const).every((k) => [0, 1].every((i) => Math.abs(a[k][i]! - b[k][i]!) <= (b[k][1] - b[k][0]) / 100));

const moved = (view: PlaneWindow, dx: number, dy: number): PlaneWindow => ({ x: [view.x[0] + dx, view.x[1] + dx], y: [view.y[0] + dy, view.y[1] + dy] });

/** A name with an index: `D_1` is drawn as D with a lowered 1. */
function Name({ text }: { text: string }) {
  const [base, index] = text.split("_");
  return (
    <>
      {base}
      {index && (
        <tspan className={styles.sub} dy="0.3em">
          {index}
        </tspan>
      )}
    </>
  );
}

/** The part of the line `a x + b y = c` inside the window, or nothing. */
function visible(a: number, b: number, c: number, [x0, x1]: Pair, [y0, y1]: Pair): [Pair, Pair] | undefined {
  const found: Pair[] = [];
  if (b !== 0) for (const x of [x0, x1]) if ((c - a * x) / b >= y0 && (c - a * x) / b <= y1) found.push([x, (c - a * x) / b]);
  if (a !== 0) for (const y of [y0, y1]) if ((c - b * y) / a > x0 && (c - b * y) / a < x1) found.push([(c - b * y) / a, y]);
  if (found.length < 2) return undefined;
  found.sort((p, q) => q[1] - p[1] || p[0] - q[0]);
  return [found[0]!, found[found.length - 1]!];
}

export function PlaneChart({ title, window: given, onViewChange, onViewReset, readout, xLabel, yLabel, region, regionName, lines = [], contours: levelSets = [], curves = [], arrows = [], points = [], onPointClick }: PlaneChartProps) {
  const grid = useStore((s) => s.chartGrid);
  const clip = useId();
  // While a gesture lasts, the drawing follows it with what it already has.
  const [view, setView] = useState<PlaneWindow>();
  const [hover, setHover] = useState<number>();
  const svg = useRef<SVGSVGElement>(null);
  const drag = useRef<{ x: number; y: number; from: PlaneWindow } | undefined>(undefined);
  const settle = useRef<number | undefined>(undefined);
  const window = view ?? given;
  // A drawing with no name on its y axis (a number line) has no y numbers either.
  const M = { ...MARGIN, left: MARGIN.left + (yLabel && window.x[0] >= 0 ? AXIS_ROOM : 0) };
  // What the gesture has reached, and what was last asked of the engine.
  const latest = useRef<PlaneWindow | undefined>(undefined);
  const asked = useRef<PlaneWindow | undefined>(undefined);
  const forget = () => {
    globalThis.clearTimeout(settle.current);
    settle.current = asked.current = latest.current = undefined;
    setView(undefined);
  };
  useEffect(() => {
    // An answer older than the gesture would make the drawing jump back.
    if (drag.current || settle.current !== undefined || (asked.current && !sameWindow(given, asked.current))) return;
    forget();
  }, [given]);
  const sx = scaleLinear().domain(window.x).range([M.left, W - M.right]);
  const sy = scaleLinear().domain(window.y).range([H - M.bottom, M.top]);
  const tx = sx.ticks(8);
  const ty = yLabel ? sy.ticks(6) : [];
  // The axes go through the origin when it is in the window, otherwise along its edge.
  const axisY = sy(Math.min(Math.max(0, window.y[0]), window.y[1]));
  const axisX = sx(Math.min(Math.max(0, window.x[0]), window.x[1]));
  const onEdge = axisX <= M.left + 1;
  // The numbers of the y axis are written on its left when they fit there, inside the drawing otherwise.
  const yRoom = Math.max(0, ...ty.map((v) => formatNumber(v, 3).length)) * 7 * 1.5 + 8;
  const yInside = onEdge || axisX - yRoom < 0;
  const at = ([x, y]: Pair) => `${sx(x)},${sy(y)}`;

  const contourPaths = levelSets.flatMap((curve, c) => {
    const { nx, ny, values } = curve.grid;
    // A cell of the grid is centred on its sample: grid position g is the sample g - 0.5.
    const gx = (g: number) => sx(window.x[0] + ((g - 0.5) / (nx - 1)) * (window.x[1] - window.x[0]));
    const gy = (g: number) => sy(window.y[0] + ((g - 0.5) / (ny - 1)) * (window.y[1] - window.y[0]));
    const shapes = contours().size([nx, ny]).thresholds(curve.levels)(values.map((v) => v ?? Number.NaN));
    return shapes.map((shape, i) => {
      const d = shape.coordinates.flatMap((polygon) => polygon.map((ring) => `M${ring.map((p) => `${gx(p[0]!)},${gy(p[1]!)}`).join("L")}Z`)).join("");
      return <path key={`${c}-${i}`} className={styles.contour} data-role={curve.role} d={d} />;
    });
  });

  /** Screen position of the pointer, in the units of the drawing. */
  const locate = (clientX: number, clientY: number): Pair => {
    const box = svg.current!.getBoundingClientRect();
    return [((clientX - box.left) / box.width) * W, ((clientY - box.top) / box.height) * H];
  };
  const report = (next: PlaneWindow) => {
    asked.current = next;
    onViewChange?.(next);
  };
  const follow = (next: PlaneWindow) => {
    latest.current = next;
    setView(next);
  };
  const change = (next: PlaneWindow, wait = SETTLE) => {
    follow(next);
    globalThis.clearTimeout(settle.current);
    settle.current = globalThis.setTimeout(() => {
      settle.current = undefined;
      report(next);
    }, wait);
  };
  const centre = (): Pair => [(window.x[0] + window.x[1]) / 2, (window.y[0] + window.y[1]) / 2];

  // The wheel must not scroll the page while it zooms, which needs a listener that is not passive.
  const wheel = useRef<(event: WheelEvent) => void>(undefined);
  wheel.current = (event) => {
    event.preventDefault();
    const unit = WHEEL_UNIT[event.deltaMode] ?? 1;
    const from = latest.current ?? given;
    // A sideways swipe of a trackpad moves the drawing.
    if (!event.ctrlKey && Math.abs(event.deltaX) > Math.abs(event.deltaY)) {
      const width = svg.current!.getBoundingClientRect().width;
      change(moved(from, (event.deltaX * unit * (from.x[1] - from.x[0])) / width, 0));
      return;
    }
    // In proportion to the travel: a trackpad sends many small events, a mouse wheel a few big ones.
    const travel = event.deltaY * unit * (event.ctrlKey ? PER_PINCH : PER_PIXEL);
    const [px, py] = locate(event.clientX, event.clientY);
    const share: Pair = [(px - M.left) / (W - M.left - M.right), (H - M.bottom - py) / (H - M.top - M.bottom)];
    const at: Pair = [from.x[0] + share[0] * (from.x[1] - from.x[0]), from.y[0] + share[1] * (from.y[1] - from.y[0])];
    change(zoomed(from, Math.exp(Math.max(-MAX_STEP, Math.min(MAX_STEP, travel))), at));
  };
  const movable = onViewChange !== undefined;
  useEffect(() => {
    const element = svg.current;
    if (!movable || !element) return;
    const listener = (event: WheelEvent) => wheel.current?.(event);
    element.addEventListener("wheel", listener, { passive: false });
    return () => element.removeEventListener("wheel", listener);
  }, [movable]);
  useEffect(() => () => globalThis.clearTimeout(settle.current), []);

  const down = (event: PointerEvent<SVGSVGElement>) => {
    if (!movable || event.button !== 0 || (event.target as Element).closest("[role=button]")) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    globalThis.clearTimeout(settle.current);
    settle.current = undefined;
    drag.current = { x: event.clientX, y: event.clientY, from: latest.current ?? given };
  };
  const move = (event: PointerEvent<SVGSVGElement>) => {
    const held = drag.current;
    if (held) {
      const box = event.currentTarget.getBoundingClientRect();
      const perPixel = (span: Pair, size: number, margin: number, total: number) => (span[1] - span[0]) / (size * ((total - margin) / total));
      const dx = -(event.clientX - held.x) * perPixel(held.from.x, box.width, M.left + M.right, W);
      const dy = (event.clientY - held.y) * perPixel(held.from.y, box.height, M.top + M.bottom, H);
      follow(moved(held.from, dx, dy));
      setHover(undefined);
    } else if (readout) {
      const [px] = locate(event.clientX, event.clientY);
      setHover(px >= M.left && px <= W - M.right ? sx.invert(px) : undefined);
    }
  };
  const up = () => {
    if (!drag.current) return;
    drag.current = undefined;
    if (latest.current) report(latest.current);
  };
  const keys = (event: KeyboardEvent<SVGSVGElement>) => {
    const [dx, dy] = [(window.x[1] - window.x[0]) / 10, (window.y[1] - window.y[0]) / 10];
    const next =
      event.key === "ArrowLeft" ? moved(window, -dx, 0)
      : event.key === "ArrowRight" ? moved(window, dx, 0)
      : event.key === "ArrowUp" ? moved(window, 0, dy)
      : event.key === "ArrowDown" ? moved(window, 0, -dy)
      : event.key === "+" || event.key === "=" ? zoomed(window, 1 / 1.3, centre())
      : event.key === "-" ? zoomed(window, 1.3, centre())
      : undefined;
    if (!next) return;
    event.preventDefault();
    change(next);
  };

  // Names are placed one after the other, each away from what is already there: the points,
  // the names of the axes, then the names of the points, then those of the lines.
  const bounds: Box = { x: M.left, y: M.top, w: W - M.left - M.right, h: H - M.top - M.bottom };
  const xName = labelSize(xLabel);
  const yName = labelSize(yLabel);
  const taken: Box[] = [
    { x: W - M.right - xName.w, y: axisY - 8 - xName.h + 3, w: xName.w, h: xName.h },
    { x: axisX + 8, y: M.top + 4 - xName.h + 3, w: yName.w, h: yName.h },
    ...points.map((p): Box => ({ x: sx(p.x) - 7, y: sy(p.y) - 7, w: 14, h: 14 })),
    // A path of arrows (the iterates of a descent) is not written over either: small boxes along each arrow.
    ...arrows.flatMap((arrow) => {
      const [x1, y1, x2, y2] = [sx(arrow.from[0]), sy(arrow.from[1]), sx(arrow.to[0]), sy(arrow.to[1])];
      const pieces = Math.max(1, Math.ceil(Math.hypot(x2 - x1, y2 - y1) / 8));
      return Array.from({ length: pieces + 1 }, (_, i): Box => ({ x: x1 + ((x2 - x1) * i) / pieces - 4, y: y1 + ((y2 - y1) * i) / pieces - 4, w: 8, h: 8 }));
    }),
  ];
  const pointNames = new Map<number, Placed>();
  points.forEach((point, i) => {
    if (!point.label) return;
    const placed = placeAround(sx(point.x), sy(point.y), point.label, taken, bounds);
    taken.push(placed.box);
    pointNames.set(i, placed);
  });
  const lineNames = new Map<number, Placed>();
  lines.forEach((line, i) => {
    const ends = visible(line.a, line.b, line.c, window.x, window.y);
    if (!ends || !line.label) return;
    const [from, to] = ends;
    const placed = placeAlong([sx(from[0]), sy(from[1])], [sx(to[0]), sy(to[1])], line.label, taken, bounds);
    taken.push(placed.box);
    lineNames.set(i, placed);
  });
  const textAt = (placed: Placed) => ({ x: placed.anchor === "end" ? placed.box.x + placed.box.w - 2 : placed.box.x + 2, y: placed.baseline, textAnchor: placed.anchor });

  // Constraint lines are numbered in their order: the first six have a colour of their own, the others are neutral.
  const constraints = lines.filter((line) => line.role === "constraint");
  const toneOf = (line: (typeof lines)[number]) => (line.role === "constraint" && constraints.length > 1 ? (constraints.indexOf(line) < 6 ? constraints.indexOf(line) + 1 : 0) : undefined);
  const legend = [...curves, ...lines].filter((entry) => entry.latex);
  const shaded = Boolean(regionName && region && region.length > 2);
  const press = (id: string) => (event: KeyboardEvent<SVGGElement>) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onPointClick?.(id);
    }
  };

  return (
    <figure className={styles.figure} data-testid="plane">
      <div className={styles.canvas}>
      <svg
        ref={svg}
        className={movable ? `${styles.chart} ${styles.movable}` : styles.chart}
        viewBox={`0 0 ${W} ${H}`}
        // An image cannot hold buttons: with points to open, the drawing is a named group.
        role={movable ? "application" : onPointClick && points.some((point) => point.value) ? "group" : "img"}
        aria-label={title}
        tabIndex={movable ? 0 : undefined}
        data-window={movable ? [...window.x, ...window.y].join(" ") : undefined}
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={up}
        onPointerCancel={up}
        onPointerLeave={() => setHover(undefined)}
        onKeyDown={movable ? keys : undefined}
      >
        <clipPath id={clip}>
          <rect x={M.left} y={M.top} width={W - M.left - M.right} height={H - M.top - M.bottom} />
        </clipPath>
        {grid && ty.map((v) => <line key={`gy${v}`} className={styles.grid} x1={M.left} x2={W - M.right} y1={sy(v)} y2={sy(v)} />)}
        {grid && tx.map((v) => <line key={`gx${v}`} className={styles.grid} x1={sx(v)} x2={sx(v)} y1={M.top} y2={H - M.bottom} />)}
        <g clipPath={`url(#${clip})`}>
          {region && region.length > 2 && <polygon className={styles.region} data-role="region" points={region.map(at).join(" ")} />}
          {contourPaths}
          {curves.flatMap((curve, c) => curve.branches.map((branch, i) => <polyline key={`${c}-${i}`} className={styles.curve} data-role={curve.role} data-testid="curve" points={branch.map(at).join(" ")} />))}
        </g>
        {readout && hover !== undefined && <line className={styles.guide} x1={sx(hover)} x2={sx(hover)} y1={M.top} y2={H - M.bottom} />}
        <line className={styles.axis} x1={M.left} x2={W - M.right} y1={axisY} y2={axisY} />
        <line className={styles.axis} x1={axisX} x2={axisX} y1={M.top} y2={H - M.bottom} />
        {tx.filter((v) => v !== 0).map((v) => (
          <g key={`tx${v}`}>
            <line className={styles.axis} x1={sx(v)} x2={sx(v)} y1={axisY} y2={axisY + 4} />
            <text className={styles.tick} x={sx(v)} y={axisY + 16} textAnchor="middle">{formatNumber(v, 3)}</text>
          </g>
        ))}
        {ty.filter((v) => v !== 0).map((v) => (
          <g key={`ty${v}`}>
            <line className={styles.axis} x1={axisX - 4} x2={axisX} y1={sy(v)} y2={sy(v)} />
            {/* On the left edge of the window the margin is too narrow for the numbers: they are written inside the drawing. */}
            <text className={styles.tick} data-inside={yInside || undefined} x={yInside ? axisX + 8 : axisX - 8} y={sy(v)} dy="0.32em" textAnchor={yInside ? "start" : "end"}>{formatNumber(v, 3)}</text>
          </g>
        ))}
        <text className={styles.label} x={W - M.right} y={axisY - 8} textAnchor="end"><Name text={xLabel} /></text>
        <text className={styles.label} x={axisX + 8} y={onEdge ? M.top - 6 : M.top + 4}><Name text={yLabel} /></text>
        <g clipPath={`url(#${clip})`}>
          {lines.map((line, i) => {
            const ends = visible(line.a, line.b, line.c, window.x, window.y);
            if (!ends) return null;
            const [from, to] = ends;
            const name = lineNames.get(i);
            return (
              <g key={i}>
                <line className={styles.planeLine} data-role={line.role} data-tone={toneOf(line)} x1={sx(from[0])} y1={sy(from[1])} x2={sx(to[0])} y2={sy(to[1])} />
                {name && line.label && <text className={styles.lineLabel} data-tone={toneOf(line)} {...textAt(name)}><Name text={line.label} /></text>}
              </g>
            );
          })}
          {arrows.map((arrow, i) => {
            const [x1, y1, x2, y2] = [sx(arrow.from[0]), sy(arrow.from[1]), sx(arrow.to[0]), sy(arrow.to[1])];
            const length = Math.hypot(x2 - x1, y2 - y1) || 1;
            const [ux, uy] = [(x2 - x1) / length, (y2 - y1) / length];
            const head = [[x2, y2], [x2 - HEAD * ux + (HEAD / 2) * uy, y2 - HEAD * uy - (HEAD / 2) * ux], [x2 - HEAD * ux - (HEAD / 2) * uy, y2 - HEAD * uy + (HEAD / 2) * ux]];
            return (
              <g key={i}>
                <line className={styles.arrow} data-role={arrow.role} x1={x1} y1={y1} x2={x2 - HEAD * ux} y2={y2 - HEAD * uy} />
                <polygon className={styles.arrowHead} data-role={arrow.role} points={head.map((p) => p.join(",")).join(" ")} />
              </g>
            );
          })}
        </g>
        {points.map((point, i) => {
          const value = point.value;
          const mark = (
            <>
              <circle className={styles.vertex} data-role={point.role} cx={sx(point.x)} cy={sy(point.y)} r={point.role === "optimum" ? 5 : 4} />
              {point.label && pointNames.has(i) && <text className={styles.pointLabel} {...textAt(pointNames.get(i)!)}><Name text={point.label} /></text>}
            </>
          );
          return value && onPointClick ? (
            <g key={i} className={styles.pointButton} role="button" tabIndex={0} aria-label={point.label?.replace("_", "")} data-point={point.label} onClick={() => onPointClick(value)} onKeyDown={press(value)}>
              <circle className={styles.hit} cx={sx(point.x)} cy={sy(point.y)} r={14} />
              {mark}
            </g>
          ) : (
            <g key={i} data-point={point.label}>{mark}</g>
          );
        })}
      </svg>
      </div>
      {movable && (
        <div className={styles.viewControls}>
          <IconButton size="s" label={t("ui.plane.zoom_in")} onClick={() => change(zoomed(window, 1 / 1.4, centre()), 0)}>
            <Plus />
          </IconButton>
          <IconButton size="s" label={t("ui.plane.zoom_out")} onClick={() => change(zoomed(window, 1.4, centre()), 0)}>
            <Minus />
          </IconButton>
          <IconButton size="s" label={t("ui.plane.reset")} onClick={() => {
              forget();
              onViewReset?.();
            }}
          >
            <RotateCcw />
          </IconButton>
        </div>
      )}
      {(legend.length > 0 || shaded) && (
        <ul className={styles.legend} data-testid="plane-legend">
          {readout && hover !== undefined && (
            <li className={styles.legendItem} data-testid="plane-readout">
              <InlineMath latex="x" />
              <span className={styles.readoutValue}>≈ {formatNumber(hover, 2)}</span>
            </li>
          )}
          {shaded && (
            <li className={styles.legendItem} data-legend="region">
              <span className={styles.swatch} data-role="region" />
              {regionName}
            </li>
          )}
          {legend.map((entry, i) => (
            <li key={i} className={styles.legendItem}>
              <span className={styles.swatch} data-role={entry.role} data-tone={"a" in entry ? toneOf(entry) : undefined} />
              <InlineMath latex={entry.latex ?? ""} />
              {readout && hover !== undefined && "branches" in entry && (
                <span className={styles.readoutValue}>{(() => {
                  const y = heightAt(entry.branches, hover);
                  return y === undefined ? "" : `≈ ${formatNumber(y, 2)}`;
                })()}</span>
              )}
            </li>
          ))}
        </ul>
      )}
    </figure>
  );
}

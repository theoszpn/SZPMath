// A drawing of the plane, from tokens: a shaded region, straight lines, level curves, arrows
// and named points. It draws what it is given and computes nothing but screen positions.
import { contours } from "d3-contour";
import { scaleLinear } from "d3-scale";
import { useId, type KeyboardEvent } from "react";
import { formatNumber } from "../../i18n/format";
import { useStore } from "../../state/store";
import { InlineMath } from "../math/tex";
import styles from "./Charts.module.css";

const W = 560;
const H = 400;
const M = { top: 18, right: 18, bottom: 18, left: 18 };
const HEAD = 7;

type Pair = [number, number];

export interface PlaneChartProps {
  title: string;
  window: { x: Pair; y: Pair };
  /** Names of the axes; `x_1` is drawn with its index below the line. */
  xLabel: string;
  yLabel: string;
  /** The shaded polygon. */
  region?: Pair[];
  /** The line `a x + b y = c`; `label` is drawn next to it, `latex` is its entry in the legend. */
  lines?: { a: number; b: number; c: number; role: "constraint" | "level" | "tangent" | "asymptote"; label?: string; latex?: string }[];
  /** Graphs of functions, already limited to the window; branches are never joined. */
  curves?: { branches: Pair[][]; role: "main" | "secondary"; latex?: string }[];
  /** Level curves of a function sampled on a grid of the window (row by row from the bottom). */
  contours?: { grid: { nx: number; ny: number; values: (number | null)[] }; levels: number[]; role: "constraint" | "level" }[];
  arrows?: { from: Pair; to: Pair; role: "gradient" | "path" }[];
  points?: { x: number; y: number; role: "vertex" | "optimum" | "point"; label?: string; value?: string }[];
  /** Called with the `value` of a point when it is clicked. */
  onPointClick?: (valueId: string) => void;
}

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

export function PlaneChart({ title, window, xLabel, yLabel, region, lines = [], contours: levelSets = [], curves = [], arrows = [], points = [], onPointClick }: PlaneChartProps) {
  const grid = useStore((s) => s.chartGrid);
  const clip = useId();
  const sx = scaleLinear().domain(window.x).range([M.left, W - M.right]);
  const sy = scaleLinear().domain(window.y).range([H - M.bottom, M.top]);
  const tx = sx.ticks(8);
  const ty = sy.ticks(6);
  // The axes go through the origin when it is in the window, otherwise along its edge.
  const axisY = sy(Math.min(Math.max(0, window.y[0]), window.y[1]));
  const axisX = sx(Math.min(Math.max(0, window.x[0]), window.x[1]));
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

  const legend = [...curves, ...lines].filter((entry) => entry.latex);
  const press = (id: string) => (event: KeyboardEvent<SVGGElement>) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onPointClick?.(id);
    }
  };

  return (
    <figure className={styles.figure} data-testid="plane">
      <svg className={styles.chart} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={title}>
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
            <text className={styles.tick} x={axisX - 8} y={sy(v)} dy="0.32em" textAnchor="end">{formatNumber(v, 3)}</text>
          </g>
        ))}
        <text className={styles.label} x={W - M.right} y={axisY - 8} textAnchor="end"><Name text={xLabel} /></text>
        <text className={styles.label} x={axisX + 8} y={M.top + 4}><Name text={yLabel} /></text>
        <g clipPath={`url(#${clip})`}>
          {lines.map((line, i) => {
            const ends = visible(line.a, line.b, line.c, window.x, window.y);
            if (!ends) return null;
            const [from, to] = ends;
            // The name sits near the upper end, a little inside the drawing.
            const lx = sx(from[0] + 0.08 * (to[0] - from[0])) + 8;
            const ly = sy(from[1] + 0.08 * (to[1] - from[1])) - 6;
            return (
              <g key={i}>
                <line className={styles.planeLine} data-role={line.role} x1={sx(from[0])} y1={sy(from[1])} x2={sx(to[0])} y2={sy(to[1])} />
                {line.label && <text className={styles.lineLabel} x={lx} y={ly}><Name text={line.label} /></text>}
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
              {point.label && <text className={styles.pointLabel} x={sx(point.x) + 8} y={sy(point.y) - 8}><Name text={point.label} /></text>}
            </>
          );
          return value && onPointClick ? (
            <g key={i} className={styles.pointButton} role="button" tabIndex={0} aria-label={point.label} data-point={point.label} onClick={() => onPointClick(value)} onKeyDown={press(value)}>
              <circle className={styles.hit} cx={sx(point.x)} cy={sy(point.y)} r={14} />
              {mark}
            </g>
          ) : (
            <g key={i} data-point={point.label}>{mark}</g>
          );
        })}
      </svg>
      {legend.length > 0 && (
        <ul className={styles.legend}>
          {legend.map((entry, i) => (
            <li key={i} className={styles.legendItem}>
              <span className={styles.swatch} data-role={entry.role} />
              <InlineMath latex={entry.latex ?? ""} />
            </li>
          ))}
        </ul>
      )}
    </figure>
  );
}

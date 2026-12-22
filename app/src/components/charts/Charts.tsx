// SVG charts drawn from tokens. One frame (axes, grid, scales), several marks.
import { extent } from "d3-array";
import { scaleBand, scaleLinear, type ScaleLinear } from "d3-scale";
import { arc, area, curveStepAfter, line } from "d3-shape";
import { useState, type PointerEvent, type ReactNode } from "react";
import { formatNumber } from "../../i18n/format";
import { useStore } from "../../state/store";
import styles from "./Charts.module.css";

const W = 560;
const M = { top: 26, right: 16, bottom: 44, left: 44 };

/** A point the reader can hover: where it is, and what to show. */
interface HoverPoint {
  x: number;
  y: number;
  label: string;
}

interface FrameProps {
  x: [number, number];
  y: [number, number];
  height?: number;
  title: string;
  xLabel?: string;
  yLabel?: string;
  xTicks?: number[];
  /** How an abscissa is written, for bars named by words. */
  xFormat?: (value: number) => string;
  hideY?: boolean;
  /** Counts: no tick between two whole numbers. */
  yWhole?: boolean;
  /** Points that show a readout when the pointer is near them. */
  hover?: HoverPoint[];
  children: (scales: { sx: ScaleLinear<number, number>; sy: ScaleLinear<number, number>; h: number }) => ReactNode;
}

function pad([lo, hi]: [number, number], ratio = 0.06): [number, number] {
  const span = hi - lo || Math.abs(hi) || 1;
  return [lo - span * ratio, hi + span * ratio];
}

/** Room kept above the tallest bar, so that it does not touch the top of the drawing. */
const HEADROOM = 1.08;

const pair = (x: number, y: number) => `(${formatNumber(x, 3)} ; ${formatNumber(y, 4)})`;

function Frame({ x, y, height = 260, title, xLabel, yLabel, xTicks, xFormat, hideY, yWhole, hover, children }: FrameProps) {
  const grid = useStore((s) => s.chartGrid);
  const [active, setActive] = useState<HoverPoint>();
  const sx = scaleLinear().domain(x).range([M.left, W - M.right]);
  const sy = scaleLinear().domain(y).range([height - M.bottom, M.top]).nice();
  const tx = xTicks ?? sx.ticks(8);
  const ty = yWhole ? sy.ticks(5).filter(Number.isInteger) : sy.ticks(5);
  const bottom = height - M.bottom;

  const onMove = (event: PointerEvent<SVGSVGElement>) => {
    if (!hover?.length) return;
    const box = event.currentTarget.getBoundingClientRect();
    const px = ((event.clientX - box.left) / box.width) * W;
    let best = hover[0]!;
    for (const point of hover) if (Math.abs(sx(point.x) - px) < Math.abs(sx(best.x) - px)) best = point;
    setActive(Math.abs(sx(best.x) - px) < 40 ? best : undefined);
  };
  const tipWidth = active ? active.label.length * 6.4 + 16 : 0;
  const tipX = active ? Math.min(Math.max(sx(active.x) - tipWidth / 2, M.left), W - M.right - tipWidth) : 0;
  const tipY = active ? Math.max(sy(active.y) - 34, 2) : 0;

  return (
    <div className={styles.canvas}>
    <svg className={styles.chart} viewBox={`0 0 ${W} ${height}`} role="img" aria-label={title} onPointerMove={onMove} onPointerLeave={() => setActive(undefined)}>
      {grid && !hideY && ty.map((v) => <line key={`gy${v}`} className={styles.grid} x1={M.left} x2={W - M.right} y1={sy(v)} y2={sy(v)} />)}
      {grid && tx.map((v) => <line key={`gx${v}`} className={styles.grid} x1={sx(v)} x2={sx(v)} y1={M.top} y2={bottom} />)}
      {!hideY && ty.map((v) => (
        <g key={v}>
          <line className={styles.axis} x1={M.left - 4} x2={M.left} y1={sy(v)} y2={sy(v)} />
          <text className={styles.tick} x={M.left - 8} y={sy(v)} dy="0.32em" textAnchor="end">{formatNumber(v, 3)}</text>
        </g>
      ))}
      {tx.map((v) => (
        <g key={v}>
          <line className={styles.axis} x1={sx(v)} x2={sx(v)} y1={bottom} y2={bottom + 4} />
          <text className={styles.tick} x={sx(v)} y={bottom + 16} textAnchor="middle">{xFormat ? xFormat(v) : formatNumber(v, 3)}</text>
        </g>
      ))}
      {xLabel && <text className={styles.label} x={W - M.right} y={height - 6} textAnchor="end">{xLabel}</text>}
      {yLabel && <text className={styles.label} x={4} y={12}>{yLabel}</text>}
      {children({ sx, sy, h: height })}
      <line className={styles.axis} x1={M.left} x2={W - M.right} y1={bottom} y2={bottom} />
      {!hideY && <line className={styles.axis} x1={M.left} x2={M.left} y1={M.top} y2={bottom} />}
      {active && (
        <g pointerEvents="none">
          <line className={styles.guide} x1={sx(active.x)} x2={sx(active.x)} y1={M.top} y2={bottom} />
          <circle className={styles.hoverDot} cx={sx(active.x)} cy={sy(active.y)} r={4.5} />
          <rect className={styles.tip} x={tipX} y={tipY} width={tipWidth} height={22} rx={6} />
          <text className={styles.tipText} x={tipX + tipWidth / 2} y={tipY + 15} textAnchor="middle">{active.label}</text>
        </g>
      )}
    </svg>
    </div>
  );
}

/** Diagramme en bâtons: one thin bar per value. `selected` marks the bars of the event. */
export function BarChart(props: { data: { x: number; y: number }[]; compare?: number[]; selected?: (x: number) => boolean; names?: string[]; title: string; xLabel?: string; yLabel?: string }) {
  const xs = props.data.map((d) => d.x);
  const [lo = 0, hi = 1] = extent(xs);
  const ymax = Math.max(...props.data.map((d) => d.y), ...(props.compare ?? []), 0);
  const band = scaleBand<number>().domain(xs).range([0, W - M.left - M.right]).bandwidth();
  // Two series share the band of a bar: each one is narrower, side by side.
  const width = Math.max(2, Math.min(props.names ? 64 : 18, band * (props.compare ? 0.36 : props.names ? 0.6 : 0.5) || 6));
  return (
    <Frame yWhole={[...props.data.map((d) => d.y), ...(props.compare ?? [])].every(Number.isInteger)} x={pad([lo, hi], 0.08)} y={[0, ymax * HEADROOM]} title={props.title} xLabel={props.xLabel} yLabel={props.yLabel} xTicks={xs.length <= 16 ? xs : undefined} xFormat={props.names ? (v) => props.names![xs.indexOf(v)] ?? "" : undefined} hover={props.data.map((d, i) => ({ x: d.x, y: d.y, label: props.names ? `${props.names[i]} : ${formatNumber(d.y, 4)}${props.compare?.[i] === undefined ? "" : ` / ${formatNumber(props.compare[i], 4)}`}` : pair(d.x, d.y) }))}>
      {({ sx, sy }) => props.data.map((d, i) => {
        const other = props.compare?.[i];
        const shift = other === undefined ? 0 : width / 2;
        return (
          <g key={d.x}>
            <rect className={styles.bar} data-selected={props.selected?.(d.x) || undefined} data-dim={(props.selected && !props.selected(d.x)) || undefined} x={sx(d.x) - width / 2 - shift} width={width} y={sy(d.y)} height={sy(0) - sy(d.y)} rx={2} />
            {other !== undefined && <rect className={styles.barCompare} x={sx(d.x) - width / 2 + shift} width={width} y={sy(other)} height={sy(0) - sy(other)} rx={2} />}
          </g>
        );
      })}
    </Frame>
  );
}

/** Histogramme: rectangles on the classes, heights given (densities for unequal classes). */
export function Histogram(props: { classes: { from: number; to: number; height: number }[]; title: string; xLabel?: string; yLabel?: string }) {
  const lo = Math.min(...props.classes.map((c) => c.from));
  const hi = Math.max(...props.classes.map((c) => c.to));
  const bounds = [...new Set(props.classes.flatMap((c) => [c.from, c.to]))];
  return (
    <Frame x={[lo, hi]} y={[0, Math.max(...props.classes.map((c) => c.height)) * HEADROOM]} title={props.title} xLabel={props.xLabel} yLabel={props.yLabel} xTicks={bounds} hover={props.classes.map((c) => ({ x: (c.from + c.to) / 2, y: c.height, label: `[${formatNumber(c.from, 3)} ; ${formatNumber(c.to, 3)}[ : ${formatNumber(c.height, 4)}` }))}>
      {({ sx, sy }) => props.classes.map((c) => (
        <rect key={c.from} className={styles.histogram} x={sx(c.from)} width={sx(c.to) - sx(c.from)} y={sy(c.height)} height={sy(0) - sy(c.height)} />
      ))}
    </Frame>
  );
}

/** Line through points, with markers: cumulative curve, polygon, iterates. */
export function LineChart(props: { points: [number, number][]; title: string; xLabel?: string; yLabel?: string; markers?: boolean; step?: boolean; mark?: number; reference?: { y: number; label?: string } }) {
  const [x0 = 0, x1 = 1] = extent(props.points, (p) => p[0]);
  const [y0 = 0, y1 = 1] = extent(props.points, (p) => p[1]);
  return (
    <Frame x={pad([x0, x1], 0.04)} y={[Math.min(0, y0), y1]} title={props.title} xLabel={props.xLabel} yLabel={props.yLabel} hover={props.points.map((p) => ({ x: p[0], y: p[1], label: pair(p[0], p[1]) }))}>
      {({ sx, sy }) => (
        <>
          {props.reference && <line className={styles.reference} x1={M.left} x2={W - M.right} y1={sy(props.reference.y)} y2={sy(props.reference.y)} />}
          <path className={styles.line} d={(props.step ? line<[number, number]>().curve(curveStepAfter) : line<[number, number]>()).x((p) => sx(p[0])).y((p) => sy(p[1]))(props.points) ?? ""} />
          {props.mark !== undefined && props.reference && <line className={styles.reference} x1={sx(props.mark)} x2={sx(props.mark)} y1={sy(props.reference.y)} y2={sy(0)} />}
          {props.markers !== false && props.points.map((p, i) => <circle key={i} className={styles.dot} cx={sx(p[0])} cy={sy(p[1])} r={3} />)}
        </>
      )}
    </Frame>
  );
}

/** A density (or any curve) with the area of an event shaded. */
export function DensityChart(props: { curve: [number, number][]; shade?: [number, number]; title: string; xLabel?: string; marks?: number[] }) {
  const [x0 = 0, x1 = 1] = extent(props.curve, (p) => p[0]);
  const ymax = Math.max(...props.curve.map((p) => p[1]));
  const shaded = props.shade ? props.curve.filter((p) => p[0] >= props.shade![0] && p[0] <= props.shade![1]) : [];
  return (
    <Frame x={[x0, x1]} y={[0, ymax]} title={props.title} xLabel={props.xLabel} hideY hover={props.curve.map((p) => ({ x: p[0], y: p[1], label: pair(p[0], p[1]) }))}>
      {({ sx, sy }) => (
        <>
          {shaded.length > 1 && <path className={styles.area} d={area<[number, number]>().x((p) => sx(p[0])).y0(sy(0)).y1((p) => sy(p[1]))(shaded) ?? ""} />}
          <path className={styles.line} d={line<[number, number]>().x((p) => sx(p[0])).y((p) => sy(p[1]))(props.curve) ?? ""} />
          {props.marks?.map((m) => <line key={m} className={styles.reference} x1={sx(m)} x2={sx(m)} y1={sy(0)} y2={M.top} />)}
        </>
      )}
    </Frame>
  );
}

const FIVE = ["min", "Q₁", "Mₑ", "Q₃", "max"];

/** The labelled abscissas of a box plot: the five numbers and the outliers, dropping those too close to a more important one. */
function boxTicks(props: { min: number; q1: number; median: number; q3: number; max: number; outliers?: number[] }, all: number[]): number[] {
  const lo = Math.min(...all);
  const hi = Math.max(...all);
  const gap = ((hi - lo) / (W - M.left - M.right)) * 26 * 1.16;
  const kept: number[] = [];
  for (const v of [props.min, props.max, props.median, props.q1, props.q3, ...(props.outliers ?? [])]) if (kept.every((k) => Math.abs(k - v) >= gap)) kept.push(v);
  return kept.sort((a, b) => a - b);
}

/** Boîte à moustaches, horizontal, with outliers drawn apart. */
export function BoxPlot(props: { min: number; q1: number; median: number; q3: number; max: number; outliers?: number[]; title: string; xLabel?: string }) {
  const all = [props.min, props.max, ...(props.outliers ?? [])];
  const height = 140;
  const mid = (height - M.bottom + M.top) / 2;
  const half = 20;
  return (
    <Frame x={pad([Math.min(...all), Math.max(...all)], 0.08)} y={[0, 1]} height={height} title={props.title} xLabel={props.xLabel} hideY xTicks={boxTicks(props, all)} hover={FIVE.map((name, i) => ({ x: [props.min, props.q1, props.median, props.q3, props.max][i]!, y: 0.5, label: `${name} = ${formatNumber([props.min, props.q1, props.median, props.q3, props.max][i]!, 3)}` }))}>
      {({ sx }) => (
        <>
          <line className={styles.whisker} x1={sx(props.min)} x2={sx(props.q1)} y1={mid} y2={mid} />
          <line className={styles.whisker} x1={sx(props.q3)} x2={sx(props.max)} y1={mid} y2={mid} />
          <line className={styles.whisker} x1={sx(props.min)} x2={sx(props.min)} y1={mid - half / 2} y2={mid + half / 2} />
          <line className={styles.whisker} x1={sx(props.max)} x2={sx(props.max)} y1={mid - half / 2} y2={mid + half / 2} />
          <rect className={styles.box} x={sx(props.q1)} width={sx(props.q3) - sx(props.q1)} y={mid - half} height={half * 2} rx={4} />
          <line className={styles.median} x1={sx(props.median)} x2={sx(props.median)} y1={mid - half} y2={mid + half} />
          {props.outliers?.map((o, i) => <circle key={i} className={styles.outlier} cx={sx(o)} cy={mid} r={3.5} />)}
        </>
      )}
    </Frame>
  );
}

/** Nuage de points, with an optional fitted line y = a x + b. */
export function ScatterChart(props: { points: [number, number][]; fit?: { a: number; b: number }; curve?: [number, number][]; title: string; xLabel?: string; yLabel?: string }) {
  const [x0 = 0, x1 = 1] = extent(props.points, (p) => p[0]);
  const [y0 = 0, y1 = 1] = extent(props.points, (p) => p[1]);
  const xd = pad([x0, x1]);
  return (
    <Frame x={xd} y={pad([y0, y1])} title={props.title} xLabel={props.xLabel} yLabel={props.yLabel} hover={props.points.map((p) => ({ x: p[0], y: p[1], label: pair(p[0], p[1]) }))}>
      {({ sx, sy }) => (
        <>
          {props.fit && <line className={styles.fit} x1={sx(xd[0])} x2={sx(xd[1])} y1={sy(props.fit.a * xd[0] + props.fit.b)} y2={sy(props.fit.a * xd[1] + props.fit.b)} />}
          {props.curve && <path className={styles.fit} d={line<[number, number]>().x((p) => sx(p[0])).y((p) => sy(p[1]))(props.curve) ?? ""} />}
          {props.points.map((p, i) => <circle key={i} className={styles.point} cx={sx(p[0])} cy={sy(p[1])} r={4} />)}
        </>
      )}
    </Frame>
  );
}

const PIE_R = 100;
const PIE_H = 260;

/** Diagramme circulaire: each sector named at its middle, with its angle in degrees on hover. */
export function PieChart(props: { labels: string[]; values: number[]; title: string }) {
  const total = props.values.reduce((sum, v) => sum + v, 0) || 1;
  const sector = arc<{ startAngle: number; endAngle: number }>().innerRadius(0).outerRadius(PIE_R);
  let start = 0;
  return (
    <svg className={styles.chart} viewBox={`0 0 ${W} ${PIE_H}`} role="img" aria-label={props.title}>
      <g transform={`translate(${W / 2} ${PIE_H / 2})`}>
        {props.values.map((value, i) => {
          const angle = (value / total) * 2 * Math.PI;
          const slice = { startAngle: start, endAngle: start + angle };
          start += angle;
          const middle = slice.startAngle + angle / 2;
          const x = Math.sin(middle) * (PIE_R + 14);
          const y = -Math.cos(middle) * (PIE_R + 14);
          return (
            <g key={i}>
              <path className={styles.slice} data-shade={i % 5} d={sector(slice) ?? ""}>
                <title>{`${props.labels[i]} : ${formatNumber((value / total) * 360, 1)}°`}</title>
              </path>
              <text className={styles.tick} x={x} y={y} dy="0.32em" textAnchor={Math.abs(x) < 20 ? "middle" : x > 0 ? "start" : "end"}>{props.labels[i]}</text>
            </g>
          );
        })}
      </g>
    </svg>
  );
}

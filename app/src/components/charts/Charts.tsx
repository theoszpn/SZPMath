// SVG charts drawn from tokens. One frame (axes, grid, scales), several marks.
import { extent } from "d3-array";
import { scaleBand, scaleLinear, type ScaleLinear } from "d3-scale";
import { area, line } from "d3-shape";
import type { ReactNode } from "react";
import { formatNumber } from "../../i18n/format";
import styles from "./Charts.module.css";

const W = 560;
const M = { top: 26, right: 16, bottom: 44, left: 44 };

interface FrameProps {
  x: [number, number];
  y: [number, number];
  height?: number;
  title: string;
  xLabel?: string;
  yLabel?: string;
  xTicks?: number[];
  hideY?: boolean;
  children: (scales: { sx: ScaleLinear<number, number>; sy: ScaleLinear<number, number>; h: number }) => ReactNode;
}

function pad([lo, hi]: [number, number], ratio = 0.06): [number, number] {
  const span = hi - lo || Math.abs(hi) || 1;
  return [lo - span * ratio, hi + span * ratio];
}

function Frame({ x, y, height = 260, title, xLabel, yLabel, xTicks, hideY, children }: FrameProps) {
  const sx = scaleLinear().domain(x).range([M.left, W - M.right]);
  const sy = scaleLinear().domain(y).range([height - M.bottom, M.top]).nice();
  const tx = xTicks ?? sx.ticks(8);
  const ty = sy.ticks(5);
  return (
    <svg className={styles.chart} viewBox={`0 0 ${W} ${height}`} role="img" aria-label={title}>
      {!hideY && ty.map((v) => (
        <g key={v}>
          <line className={styles.grid} x1={M.left} x2={W - M.right} y1={sy(v)} y2={sy(v)} />
          <text className={styles.tick} x={M.left - 8} y={sy(v)} dy="0.32em" textAnchor="end">{formatNumber(v, 3)}</text>
        </g>
      ))}
      <line className={styles.axis} x1={M.left} x2={W - M.right} y1={height - M.bottom} y2={height - M.bottom} />
      {tx.map((v) => (
        <g key={v}>
          <line className={styles.axis} x1={sx(v)} x2={sx(v)} y1={height - M.bottom} y2={height - M.bottom + 4} />
          <text className={styles.tick} x={sx(v)} y={height - M.bottom + 16} textAnchor="middle">{formatNumber(v, 3)}</text>
        </g>
      ))}
      {xLabel && <text className={styles.label} x={W - M.right} y={height - 6} textAnchor="end">{xLabel}</text>}
      {yLabel && <text className={styles.label} x={4} y={12}>{yLabel}</text>}
      {children({ sx, sy, h: height })}
    </svg>
  );
}

/** Diagramme en bâtons: one thin bar per value. `selected` marks the bars of the event. */
export function BarChart(props: { data: { x: number; y: number }[]; selected?: (x: number) => boolean; title: string; xLabel?: string; yLabel?: string }) {
  const xs = props.data.map((d) => d.x);
  const [lo = 0, hi = 1] = extent(xs);
  const ymax = Math.max(...props.data.map((d) => d.y), 0);
  const band = scaleBand<number>().domain(xs).range([0, W - M.left - M.right]).bandwidth();
  const width = Math.max(2, Math.min(18, band * 0.5 || 6));
  return (
    <Frame x={pad([lo, hi], 0.08)} y={[0, ymax]} title={props.title} xLabel={props.xLabel} yLabel={props.yLabel} xTicks={xs.length <= 16 ? xs : undefined}>
      {({ sx, sy }) => props.data.map((d) => (
        <rect key={d.x} className={styles.bar} data-selected={props.selected?.(d.x) || undefined} data-dim={(props.selected && !props.selected(d.x)) || undefined} x={sx(d.x) - width / 2} width={width} y={sy(d.y)} height={sy(0) - sy(d.y)} rx={2} />
      ))}
    </Frame>
  );
}

/** Histogramme: rectangles on the classes, heights given (densities for unequal classes). */
export function Histogram(props: { classes: { from: number; to: number; height: number }[]; title: string; xLabel?: string; yLabel?: string }) {
  const lo = Math.min(...props.classes.map((c) => c.from));
  const hi = Math.max(...props.classes.map((c) => c.to));
  const bounds = [...new Set(props.classes.flatMap((c) => [c.from, c.to]))];
  return (
    <Frame x={[lo, hi]} y={[0, Math.max(...props.classes.map((c) => c.height))]} title={props.title} xLabel={props.xLabel} yLabel={props.yLabel} xTicks={bounds}>
      {({ sx, sy }) => props.classes.map((c) => (
        <rect key={c.from} className={styles.histogram} x={sx(c.from)} width={sx(c.to) - sx(c.from)} y={sy(c.height)} height={sy(0) - sy(c.height)} />
      ))}
    </Frame>
  );
}

/** Line through points, with markers: cumulative curve, polygon, iterates. */
export function LineChart(props: { points: [number, number][]; title: string; xLabel?: string; yLabel?: string; markers?: boolean; reference?: { y: number; label?: string } }) {
  const [x0 = 0, x1 = 1] = extent(props.points, (p) => p[0]);
  const [y0 = 0, y1 = 1] = extent(props.points, (p) => p[1]);
  return (
    <Frame x={pad([x0, x1], 0.04)} y={[Math.min(0, y0), y1]} title={props.title} xLabel={props.xLabel} yLabel={props.yLabel}>
      {({ sx, sy }) => (
        <>
          {props.reference && <line className={styles.reference} x1={M.left} x2={W - M.right} y1={sy(props.reference.y)} y2={sy(props.reference.y)} />}
          <path className={styles.line} d={line<[number, number]>().x((p) => sx(p[0])).y((p) => sy(p[1]))(props.points) ?? ""} />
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
    <Frame x={[x0, x1]} y={[0, ymax]} title={props.title} xLabel={props.xLabel} hideY>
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

/** Boîte à moustaches, horizontal, with outliers drawn apart. */
export function BoxPlot(props: { min: number; q1: number; median: number; q3: number; max: number; outliers?: number[]; title: string; xLabel?: string }) {
  const all = [props.min, props.max, ...(props.outliers ?? [])];
  const height = 140;
  const mid = (height - M.bottom + M.top) / 2;
  const half = 20;
  return (
    <Frame x={pad([Math.min(...all), Math.max(...all)], 0.08)} y={[0, 1]} height={height} title={props.title} xLabel={props.xLabel} hideY xTicks={[props.min, props.q1, props.median, props.q3, props.max]}>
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
export function ScatterChart(props: { points: [number, number][]; fit?: { a: number; b: number }; title: string; xLabel?: string; yLabel?: string }) {
  const [x0 = 0, x1 = 1] = extent(props.points, (p) => p[0]);
  const [y0 = 0, y1 = 1] = extent(props.points, (p) => p[1]);
  const xd = pad([x0, x1]);
  return (
    <Frame x={xd} y={pad([y0, y1])} title={props.title} xLabel={props.xLabel} yLabel={props.yLabel}>
      {({ sx, sy }) => (
        <>
          {props.fit && <line className={styles.fit} x1={sx(xd[0])} x2={sx(xd[1])} y1={sy(props.fit.a * xd[0] + props.fit.b)} y2={sy(props.fit.a * xd[1] + props.fit.b)} />}
          {props.points.map((p, i) => <circle key={i} className={styles.point} cx={sx(p[0])} cy={sy(p[1])} r={4} />)}
        </>
      )}
    </Frame>
  );
}

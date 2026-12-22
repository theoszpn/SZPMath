// Draws a `chart` block of a trace with the shared chart components.
import type { ChartBlock } from "../../engine/protocol";
import { t } from "../../i18n";
import { BarChart, BoxPlot, Histogram, LineChart, PieChart, ScatterChart } from "./Charts";
import styles from "./Charts.module.css";

export function ChartView({ block }: { block: ChartBlock }) {
  const title = t(block.titleKey);
  const xLabel = block.xKey ? t(block.xKey) : undefined;
  const yLabel = block.yKey ? t(block.yKey) : undefined;
  const data = block.data ?? [];
  const chart = () => {
    switch (block.kind) {
      case "bars":
        return <BarChart title={title} xLabel={xLabel} yLabel={yLabel} names={block.labels} compare={block.compare} selected={block.marked ? (x) => block.marked!.includes(x) : undefined} data={data.map(([x, y]) => ({ x, y }))} />;
      case "histogram":
        return <Histogram title={title} xLabel={xLabel} yLabel={yLabel} classes={(block.classes ?? []).map(([from, to, height]) => ({ from, to, height }))} />;
      case "pie":
        return <PieChart title={title} labels={block.labels ?? []} values={block.values ?? []} />;
      case "cumulative":
        return <LineChart title={title} xLabel={xLabel} yLabel={yLabel} points={data} step={block.step} mark={block.mark} reference={block.level === undefined ? undefined : { y: block.level }} />;
      case "box":
        return block.box ? <BoxPlot title={title} xLabel={xLabel} {...block.box} /> : null;
      case "scatter":
        return <ScatterChart title={title} xLabel={xLabel} yLabel={yLabel} points={data} fit={block.line} curve={block.curve} />;
    }
  };
  return (
    <figure className={styles.figure} data-chart={block.kind}>
      <figcaption className={styles.caption}>{title}</figcaption>
      {chart()}
      {block.kind === "bars" && block.compare && block.seriesKeys && (
        <ul className={styles.legend}>
          {block.seriesKeys.map((key, i) => (
            <li key={key} className={styles.legendItem}>
              <span className={styles.swatch} data-role={i === 0 ? "bar" : "compare"} aria-hidden />
              {t(key)}
            </li>
          ))}
        </ul>
      )}
    </figure>
  );
}

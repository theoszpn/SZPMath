// The main renderer of a trace: the whole derivation, top to bottom (SPEC §8.1).
// It maps blocks to shared components and contains no mathematics.
import { createContext, useContext, type ReactNode } from "react";
import { Pinned } from "../components/charts/Pinned";
import { PlaneChart } from "../components/charts/Plane";
import { Callout, DataTableDisplay, MatrixDisplay, ResultBox, RuleBox, SystemDisplay, VariationTable } from "../components/math/Display";
import { InlineMath, MathBlock } from "../components/math/tex";
import { ChartView } from "../components/charts/ChartView";
import { Tag } from "../components/Surface";
import type { Block, Step, TableCell, Trace } from "../engine/protocol";
import { t } from "../i18n";
import { useStore } from "../state/store";
import FadeContent from "../vendor/react-bits/FadeContent";
import { useTrace } from "./context";
import { RichText } from "./RichText";
import styles from "./Trace.module.css";

/** The drawing of the explanation that can be pinned at its top, and whether it is. */
const PinnedDrawing = createContext<{ block: Block | undefined; pinned: boolean }>({ block: undefined, pinned: false });

export function BlockView({ block }: { block: Block }) {
  const { display, compact, onValue, columnTones } = useTrace();
  const drawing = useContext(PinnedDrawing);
  switch (block.type) {
    case "paragraph":
      return (
        <p>
          <RichText text={block.text} />
        </p>
      );
    case "math":
      // Left-aligned, like the lines of a written solution.
      return <MathBlock latex={block.latex} align="start" onValueClick={onValue ? (id) => onValue(id) : undefined} />;
    case "callout":
      return (
        <Callout tone={block.tone === "hors-programme" ? "remark" : block.tone}>
          {block.tone === "hors-programme" && (
            <>
              <Tag tone="note">{t("label.hors-programme")}</Tag>{" "}
            </>
          )}
          <RichText text={block.text} />
        </Callout>
      );
    case "result":
      return (
        <ResultBox tone={block.tone}>
          <RichText text={block.text} />
        </ResultBox>
      );
    case "rule":
      return <RuleBox name={t(block.nameKey)} latex={block.latex} />;
    case "matrices":
    {
      const shown = block.items.map((item, i) =>
            item.kind === "latex" ? (
              <InlineMath key={i} latex={item.latex} onValueClick={onValue ? (id) => onValue(id) : undefined} />
            ) : (
              <MatrixDisplay
                key={i}
                rows={item.rows}
                delimiter={item.delimiter}
                augmented={item.augmented}
                highlight={item.highlight}
                colTones={item.delimiter !== "bars" && !item.augmented && item.rows.length === columnTones?.length && item.rows[0]?.length === columnTones.length ? columnTones : undefined}
                size={compact ? "s" : "m"}
                onCellClick={
                  onValue && item.cellValues
                    ? (row, col) => {
                        const id = item.cellValues?.[row]?.[col];
                        if (id) onValue(id);
                      }
                    : undefined
                }
              />
            ),
      );
      // What is written before a matrix (its name, an equals sign, a factor) stays on its line.
      const groups: ReactNode[][] = [[]];
      block.items.forEach((item, i) => {
        groups[groups.length - 1]!.push(shown[i]);
        if (item.kind !== "latex" && i < block.items.length - 1) groups.push([]);
      });
      return (
        <div className={styles.matrices}>
          {groups.map((group, i) => (
            <span key={i} className={styles.matricesGroup}>
              {group}
            </span>
          ))}
        </div>
      );
    }
    case "table": {
      const cell = (content: TableCell) => ("latex" in content ? <InlineMath latex={content.latex} onValueClick={onValue ? (id) => onValue(id) : undefined} /> : <RichText text={content.text} />);
      return <DataTableDisplay align="start" columns={block.head.map(cell)} rows={block.rows.map((row) => row.map(cell))} highlight={block.highlight} />;
    }
    case "variation-table":
      return <VariationTable variable={block.variable} signLabel={block.signLabel} funcLabel={block.funcLabel} points={block.points} intervals={block.intervals} onValueClick={onValue} />;
    case "chart":
      return <ChartView block={block} />;
    case "plot": {
      const chart = (
        <PlaneChart
          title={t(block.titleKey)}
          window={block.window}
          xLabel={block.xLabel}
          yLabel={block.yLabel}
          region={block.region}
          lines={block.lines}
          contours={block.contours}
          arrows={block.arrows}
          points={block.points}
          curves={block.curves}
          onPointClick={onValue}
        />
      );
      if (block !== drawing.block) return chart;
      // While pinned it is shown at the top of the explanation instead of here.
      return drawing.pinned ? null : <Pinned>{chart}</Pinned>;
    }
    case "system":
      if (display === "brace") return <SystemDisplay rows={block.brace.rows} labels={block.brace.labels} />;
      return (
        <MatrixDisplay
          rows={block.matrix.rows}
          augmented={block.matrix.augmented}
          colHeads={block.matrix.colHeads}
          highlight={block.matrix.highlight}
          rowNotes={block.matrix.rowNotes.some(Boolean) ? block.matrix.rowNotes : undefined}
          size={compact ? "s" : "m"}
          onCellClick={
            onValue
              ? (row, col) => {
                  const id = block.matrix.cellValues[row]?.[col];
                  if (id) onValue(id);
                }
              : undefined
          }
        />
      );
  }
}

/** What a step shows: its blocks, then its titled children, each folded or open as the solver decided. */
export function StepBody({ step }: { step: Step }) {
  const { trace } = useTrace();
  const children = trace ? step.children.map((id) => trace.steps.find((s) => s.id === id)).filter((child): child is Step => Boolean(child?.title)) : [];
  return (
    <>
      {step.blocks.map((block, i) => (
        <BlockView key={i} block={block} />
      ))}
      {children.map((child) => (
        <details key={child.id} className={styles.substep} open={!child.collapsed} data-step={child.id} data-kind={child.kind}>
          <summary className={styles.substepTitle}>
            <span>{child.title && <RichText text={child.title} />}</span>
          </summary>
          <div className={styles.substepBody}>
            <StepBody step={child} />
          </div>
        </details>
      ))}
    </>
  );
}

export function StepView({ step, number }: { step: Step; number?: number }) {
  return (
    <section className={styles.step} data-step={step.id} data-kind={step.kind}>
      {step.title && (
        <h3 className={styles.stepTitle}>
          {number !== undefined && <span className={styles.stepNumber}>{number}</span>}
          <span>
            <RichText text={step.title} />
          </span>
        </h3>
      )}
      <StepBody step={step} />
    </section>
  );
}

export function Explanation({ trace }: { trace: Trace }) {
  const top = trace.steps.filter((step) => step.parentId === null);
  let number = 0;
  const pinned = useStore((s) => s.pinGraph);
  const drawing = trace.steps.flatMap((step) => step.blocks).find((block) => block.type === "plot");
  return (
    <article className={styles.explanation} data-testid="explanation">
      {pinned && drawing && (
        <Pinned>
          <BlockView block={drawing} />
        </Pinned>
      )}
      <PinnedDrawing.Provider value={{ block: drawing, pinned }}>
      <FadeContent trigger="mount" duration={0.3} stagger={0.04} className={styles.flow}>
        <div>
          {trace.intro.map((block, i) => (
            <BlockView key={i} block={block} />
          ))}
        </div>
        {trace.phases.map((phase) => {
          const steps = top.filter((step) => step.phase === phase.id);
          if (steps.length === 0) return null;
          return (
            <div key={phase.id} data-phase={phase.id}>
              <h2 className={styles.phase}>{t(phase.titleKey)}</h2>
              {steps.map((step) => (
                <StepView key={step.id} step={step} number={++number} />
              ))}
            </div>
          );
        })}
        <div data-phase="conclusion">
          <h2 className={styles.phase}>{t("trace.conclusion")}</h2>
          {trace.conclusion.map((block, i) => (
            <BlockView key={i} block={block} />
          ))}
        </div>
      </FadeContent>
      </PinnedDrawing.Provider>
    </article>
  );
}

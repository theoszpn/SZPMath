// The main renderer of a trace: the whole derivation, top to bottom (SPEC §8.1).
// It maps blocks to shared components and contains no mathematics.
import { Callout, MatrixDisplay, ResultBox, RuleBox, SystemDisplay } from "../components/math/Display";
import { MathBlock } from "../components/math/tex";
import { Tag } from "../components/Surface";
import type { Block, Step, Trace } from "../engine/protocol";
import { t } from "../i18n";
import FadeContent from "../vendor/react-bits/FadeContent";
import { useTrace } from "./context";
import { RichText } from "./RichText";
import styles from "./Trace.module.css";

export function BlockView({ block }: { block: Block }) {
  const { display, compact, onValue } = useTrace();
  switch (block.type) {
    case "paragraph":
      return (
        <p>
          <RichText text={block.text} />
        </p>
      );
    case "math":
      return <MathBlock latex={block.latex} onValueClick={onValue ? (id) => onValue(id) : undefined} />;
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
      {step.blocks.map((block, i) => (
        <BlockView key={i} block={block} />
      ))}
    </section>
  );
}

export function Explanation({ trace }: { trace: Trace }) {
  const top = trace.steps.filter((step) => step.parentId === null);
  let number = 0;
  return (
    <article className={styles.explanation} data-testid="explanation">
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
    </article>
  );
}

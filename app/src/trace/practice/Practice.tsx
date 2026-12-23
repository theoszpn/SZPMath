// Practice mode (SPEC §8.3): the checkpoints of a trace asked as questions, marked by the
// engine. A wrong answer can be retried, corrected, or taken step by step with the page's guide.
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Button } from "../../components/Button";
import { cx } from "../../components/cx";
import { MatrixInput } from "../../components/math/MatrixInput";
import { InlineMath, plainMath } from "../../components/math/tex";
import { PracticeStepper } from "../../components/PracticeStepper";
import { Tag } from "../../components/Surface";
import { TextField } from "../../components/Field";
import { engine, EngineRequestError } from "../../engine/client";
import type { Question, Trace, Verdict } from "../../engine/protocol";
import { t } from "../../i18n";
import { addAttempt } from "../../platform/storage";
import { TraceContext, useTrace } from "../context";
import { StepView } from "../Explanation";
import { NoteText, RichText } from "../RichText";
import styles from "./Practice.module.css";

export interface GuideProps {
  question: Question;
  /** Called when the guided work reaches the answer. */
  onSolved: () => void;
}

export interface PracticeProps {
  /** Engine page id, and "module/page" for the statistics. */
  page: string;
  pageKey: string;
  trace: Trace;
  /** The state the answers apply to, passed to the engine's `check`. */
  context: unknown;
  statement: ReactNode;
  /** Shape of a matrix answer. */
  matrixShape?: { rows: number; cols: number; augmented?: number; colHeads?: string[] };
  /** Step-by-step help for a question that `decomposes`. */
  guide?: (props: GuideProps) => ReactNode;
  onShowExplanation: () => void;
  footer?: ReactNode;
}

type Answer = { matrix?: string[][]; selected?: string[]; choice?: string; values?: Record<string, string>; value?: string };
interface Progress {
  answer: Answer;
  verdict?: Verdict;
  checking?: boolean;
  attempts: number;
  helped?: boolean;
  correction?: boolean;
  guided?: boolean;
  solved?: boolean;
  firstTry?: boolean;
  /** The engine could not read the answer (empty, malformed): it is not an attempt and is not called wrong. */
  unreadable?: boolean;
  /** The answers already judged: giving one again is not a new attempt. */
  judged?: string[];
}

/** Two answers are the same whatever the spaces around them and the order the options were ticked in. */
function answerKey(answer: Answer): string {
  const clean = (value: unknown): unknown =>
    typeof value === "string" ? value.trim()
    : Array.isArray(value) ? value.map(clean)
    : value && typeof value === "object" ? Object.fromEntries(Object.entries(value).sort().map(([name, x]) => [name, clean(x)]))
    : value;
  return JSON.stringify(clean({ ...answer, selected: answer.selected && [...answer.selected].sort() }));
}

const TONE = { correct: "success", "valid-alternative": "success", incorrect: "danger" } as const;

function AnswerInput({ question, answer, onChange, shape, wrong }: { question: Question; answer: Answer; onChange: (answer: Answer) => void; shape: PracticeProps["matrixShape"]; wrong: string[] }) {
  // A question may give the size of its own matrix answer; otherwise the page's shape applies.
  if (question.shape) shape = { ...question.shape };
  if (question.answerType === "expression" || question.answerType === "number") {
    return <TextField mono value={answer.value ?? ""} invalid={wrong.length > 0} aria-label={t("practice.answer.single")} onChange={(value) => onChange({ value })} />;
  }
  if (question.answerType === "matrix" && shape) {
    const value = answer.matrix ?? Array.from({ length: shape.rows }, () => Array.from({ length: shape.cols }, () => ""));
    return <MatrixInput label={t("practice.answer.matrix")} value={value} onChange={(matrix) => onChange({ matrix })} augmented={shape.augmented} colHeads={shape.colHeads} resizable={false} />;
  }
  if (question.answerType === "choices") {
    const selected = answer.selected ?? [];
    return (
      <div className={styles.options} role="group">
        {question.options?.map((option) => {
          const on = selected.includes(option.id);
          return (
            <button key={option.id} type="button" data-option={option.id} className={cx(styles.option, on && styles.optionOn)} aria-pressed={on} aria-label={option.latex ? plainMath(option.latex) : undefined} onClick={() => onChange({ selected: on ? selected.filter((id) => id !== option.id) : [...selected, option.id] })}>
              {option.latex ? <InlineMath latex={option.latex} /> : t(option.key ?? "")}
            </button>
          );
        })}
      </div>
    );
  }
  if (question.answerType === "choice") {
    return (
      <div className={styles.options} role="radiogroup">
        {question.options?.map((option) => (
          <button key={option.id} type="button" role="radio" data-option={option.id} aria-checked={answer.choice === option.id} aria-label={option.latex ? plainMath(option.latex) : undefined} className={cx(styles.option, answer.choice === option.id && styles.optionOn)} onClick={() => onChange({ choice: option.id })}>
            {option.latex ? <InlineMath latex={option.latex} /> : t(option.key ?? "")}
          </button>
        ))}
      </div>
    );
  }
  if (question.answerType === "expressions") {
    const values = answer.values ?? {};
    return (
      <div className={styles.fields}>
        {question.options?.map((option) => (
          <label key={option.id} className={styles.fieldRow}>
            {/* An option is named by notation (`x_1`) or by words from the locale. */}
            {option.latex ? <InlineMath latex={`${option.latex} =`} /> : <span>{t(option.key ?? "")}</span>}
            <TextField
              mono
              value={values[option.id] ?? ""}
              invalid={wrong.includes(option.id)}
              aria-label={option.latex ? t("practice.answer.value", { name: option.latex.replace(/[\\_{}]/g, "") }) : t(option.key ?? "")}
              onChange={(text) => onChange({ values: { ...values, [option.id]: text } })}
            />
          </label>
        ))}
      </div>
    );
  }
  return null;
}

export function Practice({ page, pageKey, trace, context, statement, matrixShape, guide, onShowExplanation, footer }: PracticeProps) {
  const questions = trace.questions;
  const shown = useTrace();
  const [step, setStep] = useState(0);
  const [reached, setReached] = useState(0);
  const [done, setDone] = useState(false);
  const [progress, setProgress] = useState<Record<string, Progress>>({});
  // After a validation the verdict is brought into view: in a small window it lands below the edge.
  const feedback = useRef<HTMLDivElement>(null);
  const [judged, setJudged] = useState(0);
  useEffect(() => {
    if (!judged) return;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    feedback.current?.scrollIntoView({ block: "nearest", behavior: still ? "auto" : "smooth" });
  }, [judged]);
  const state = (id: string): Progress => progress[id] ?? { answer: {}, attempts: 0 };
  const update = (id: string, patch: Partial<Progress>) => setProgress((current) => ({ ...current, [id]: { ...(current[id] ?? { answer: {}, attempts: 0 }), ...patch } }));

  const validate = async (question: Question) => {
    const current = state(question.id);
    // A matrix left blank is not an answer: the engine would read its empty cells as zeros.
    if (question.answerType === "matrix" && !(current.answer.matrix ?? []).some((row) => row.some((cell) => cell.trim() !== ""))) {
      update(question.id, { unreadable: true, verdict: { verdict: "incorrect", noteKey: "practice.answer.blank", params: {} } });
      setJudged((n) => n + 1);
      return;
    }
    const given = answerKey(current.answer);
    // Judged once already: its verdict is shown again, and nothing is counted.
    if (current.judged?.includes(given) && !current.unreadable && current.verdict && given === current.judged.at(-1)) {
      setJudged((n) => n + 1);
      return;
    }
    update(question.id, { checking: true });
    let verdict: Verdict;
    try {
      verdict = await engine.check(page, question.kind, current.answer, context);
    } catch (error) {
      // An answer the engine cannot read is not an attempt: say what is wrong and let the student fix it.
      const unreadable = error instanceof EngineRequestError && error.error.kind === "invalid-input";
      update(question.id, { checking: false, unreadable: true, verdict: { verdict: "incorrect", noteKey: unreadable ? error.error.messageKey : "page.error.title", params: unreadable ? error.error.params : {} } });
      setJudged((n) => n + 1);
      return;
    }
    const solved = verdict.verdict !== "incorrect";
    const again = Boolean(current.judged?.includes(given));
    update(question.id, {
      checking: false,
      unreadable: false,
      verdict,
      attempts: current.attempts + (again ? 0 : 1),
      solved: current.solved || solved,
      firstTry: current.attempts === 0 ? solved : current.firstTry,
      // The last one judged is last.
      judged: [...(current.judged ?? []).filter((key) => key !== given), given],
    });
    setJudged((n) => n + 1);
    if (again) return;
    const concepts = trace.steps.find((s) => s.id === question.stepId)?.concepts ?? [];
    void addAttempt({ page: pageKey, kind: question.kind, concepts, verdict: verdict.verdict, helped: Boolean(current.helped), first: current.attempts === 0 });
  };

  if (done) {
    const first = questions.filter((q) => progress[q.id]?.firstTry).length;
    return (
      <div className={styles.practice} data-testid="practice-done">
        <h2 className={styles.heading}>{t("practice.done.title")}</h2>
        <p>{t("practice.done.score", { count: first, total: questions.length })}</p>
        <div className={styles.actions}>
          <Button onClick={onShowExplanation}>{t("practice.done.explanation")}</Button>
        </div>
        {footer}
      </div>
    );
  }

  const steps = questions.map((question) => {
    const current = state(question.id);
    const correctionStep = question.stepId ? trace.steps.find((s) => s.id === question.stepId) : undefined;
    const wrong = (current.verdict?.["wrong"] as string[] | undefined) ?? [];
    return {
      title: t(`${question.prompt.key}.short`),
      content: (
        <div className={styles.question} data-question={question.id}>
          <p className={styles.prompt}>
            <RichText text={question.prompt} />
          </p>
          {current.guided && guide ? (
            guide({ question, onSolved: () => update(question.id, { solved: true }) })
          ) : (
            <>
              {/* Once the correction is on screen the question is over: the answer stays, locked. */}
              <fieldset className={styles.answer} disabled={current.correction}>
                <AnswerInput question={question} answer={current.answer} shape={matrixShape} wrong={wrong} onChange={(answer) => update(question.id, { answer })} />
              </fieldset>
              <div className={styles.actions}>
                <Button variant="primary" loading={current.checking} disabled={current.correction} onClick={() => void validate(question)} data-testid="validate">
                  {t("practice.validate")}
                </Button>
                {current.verdict?.verdict === "incorrect" && question.decomposes && guide && !current.correction && (
                  <Button onClick={() => update(question.id, { guided: true, helped: true })}>{t("practice.guide")}</Button>
                )}
                {current.verdict?.verdict === "incorrect" && correctionStep && !current.correction && (
                  <Button variant="ghost" onClick={() => update(question.id, { correction: true, helped: true, solved: true })}>
                    {t("practice.correction")}
                  </Button>
                )}
              </div>
            </>
          )}
          {/* The live region is there before the verdict: one inserted with its text is not always read out. */}
          <div ref={feedback} className={styles.verdictRegion} role="status">
            {current.verdict && !current.guided && (
              <div className={styles.feedback} data-verdict={current.verdict.verdict} data-unreadable={current.unreadable || undefined}>
                <Tag tone={current.unreadable ? "warning" : TONE[current.verdict.verdict]}>{t(current.unreadable ? "practice.verdict.unreadable" : `practice.verdict.${current.verdict.verdict}`)}</Tag>
                {current.verdict.noteKey && (
                  <span>
                    <NoteText noteKey={current.verdict.noteKey} params={current.verdict.params} />
                  </span>
                )}
              </div>
            )}
          </div>
          {current.correction && correctionStep && (
            <div className={styles.correction}>
              <span className={styles.correctionTitle}>{t("practice.correction.title")}</span>
              <StepView step={correctionStep} />
            </div>
          )}
        </div>
      ),
    };
  });

  const active = questions[step];
  return (
    <div className={styles.practice} data-testid="practice">
      <div className={styles.statement} data-testid="practice-statement">
        <span className={styles.label}>{t("practice.statement")}</span>
        <TraceContext.Provider value={{ ...shown, compact: true }}>{statement}</TraceContext.Provider>
      </div>
      <PracticeStepper
        steps={steps}
        step={step}
        reached={reached}
        onStepChange={(next) => { setStep(next); setReached((r) => Math.max(r, next)); }}
        nextDisabled={!active || !state(active.id).solved}
        onDone={() => setDone(true)}
      />
      {footer}
    </div>
  );
}

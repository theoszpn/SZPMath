// Step-by-step help for the échelonnement: the student gives one row operation at a time.
// Any valid operation is accepted; the engine applies it and continues from the new state,
// noting what the course method would have done when it differs (SPEC §8.3).
import { Undo2 } from "lucide-react";
import { useState } from "react";
import { Button, IconButton } from "../../../components/Button";
import { MatrixDisplay } from "../../../components/math/Display";
import { RowOperationField } from "../../../components/math/ExpressionField";
import { InlineMath } from "../../../components/math/tex";
import { Tag } from "../../../components/Surface";
import { engine } from "../../../engine/client";
import type { Verdict } from "../../../engine/protocol";
import { t } from "../../../i18n";
import { NoteText } from "../../../trace/RichText";
import styles from "../../../trace/practice/Practice.module.css";

interface State {
  rows: string[][];
  latex: string[][];
}
interface Entry extends State {
  operation: string;
  verdict: Verdict;
}

export function RowOperationGuide(props: { page: string; initial: State; colHeads: string[]; onSolved: () => void }) {
  const [log, setLog] = useState<Entry[]>([]);
  const [text, setText] = useState("");
  const [refused, setRefused] = useState<Verdict>();
  const [finished, setFinished] = useState(false);
  const current = log[log.length - 1] ?? props.initial;

  const apply = async () => {
    if (!text.trim()) return;
    const verdict = await engine.check(props.page, "gauss.row_operation", { text }, { matrix: current.rows }).catch((): Verdict => ({ verdict: "incorrect", noteKey: "gauss.check.not_an_operation", params: {} }));
    if (verdict.verdict === "incorrect") {
      setRefused(verdict);
      return;
    }
    setRefused(undefined);
    setLog([...log, { rows: verdict["nextState"] as string[][], latex: verdict["nextStateLatex"] as string[][], operation: verdict["operation"] as string, verdict }]);
    setText("");
    if (verdict["echelon"]) {
      setFinished(true);
      props.onSolved();
    }
  };

  return (
    <div className={styles.guide} data-testid="guide">
      <p>{t("practice.guide.intro")}</p>
      <MatrixDisplay rows={current.latex} augmented={1} colHeads={props.colHeads} size="s" />
      {log.length > 0 && (
        <ol className={styles.log}>
          {log.map((entry, i) => (
            <li key={i}>
              <InlineMath latex={entry.operation} />
              <Tag tone="success">{t(`practice.verdict.${entry.verdict.verdict}`)}</Tag>
              {entry.verdict.noteKey && (
                <span>
                  <NoteText noteKey={entry.verdict.noteKey} params={entry.verdict.params} />
                </span>
              )}
            </li>
          ))}
        </ol>
      )}
      {finished ? (
        <p role="status">{t("practice.guide.done")}</p>
      ) : (
        <form
          className={styles.guideRow}
          onSubmit={(event) => {
            event.preventDefault();
            void apply();
          }}
        >
          <RowOperationField label={t("practice.guide.operation")} value={text} onChange={setText} placeholder="L2 <- L2 - 2L1" />
          <Button variant="primary" type="submit" data-testid="apply-operation">
            {t("practice.guide.apply")}
          </Button>
          {log.length > 0 && (
            <IconButton label={t("practice.guide.undo")} onClick={() => setLog(log.slice(0, -1))}>
              <Undo2 />
            </IconButton>
          )}
        </form>
      )}
      {refused?.noteKey && (
        <p className={styles.feedback} role="alert">
          <Tag tone="danger">{t("practice.verdict.incorrect")}</Tag>
          <span>
            <NoteText noteKey={refused.noteKey} params={refused.params} />
          </span>
        </p>
      )}
    </div>
  );
}

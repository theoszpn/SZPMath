// Milestone 1 slice: proves the chain engine -> trace -> rendered, clickable mathematics.
// Replaced by the real shell at milestone 2 and by the Gauss page at milestone 3.
import katex from "katex";
import "katex/dist/katex.min.css";
import { useEffect, useState, type MouseEvent } from "react";
import { engine, type EngineState } from "../engine/client";
import type { Block, Token, Trace } from "../engine/protocol";
import { t } from "../i18n";
import styles from "./Spike.module.css";

const INPUT = {
  matrix: [
    ["2", "1", "-1"],
    ["1", "3", "2"],
    ["4", "0", "1"],
  ],
  rhs: ["3", "1", "5"],
};

function tex(latex: string, display = false): string {
  return katex.renderToString(latex, {
    displayMode: display,
    throwOnError: false,
    strict: false,
    trust: (context) => context.command === "\\htmlData",
  });
}

function TokenView({ token, trace }: { token: Token; trace: Trace }) {
  if (token.type === "text") return <>{t(token.key, token.params)} </>;
  if (token.type === "math") return <span dangerouslySetInnerHTML={{ __html: tex(token.latex) }} />;
  if (token.type === "value") {
    const value = trace.values[token.valueId];
    return (
      <span
        className={styles.value}
        data-v={token.valueId}
        dangerouslySetInnerHTML={{ __html: tex(value?.latex ?? "") }}
      />
    );
  }
  return <>{token.conceptId}</>;
}

function BlockView({ block, trace }: { block: Block; trace: Trace }) {
  if (block.type === "paragraph" || block.type === "result") {
    return (
      <p className={block.type === "result" ? styles.result : undefined} data-block={block.type}>
        {block.tokens.map((token, i) => (
          <TokenView key={i} token={token} trace={trace} />
        ))}
      </p>
    );
  }
  if (block.type === "math") {
    return <div data-block="math" dangerouslySetInnerHTML={{ __html: tex(block.latex, true) }} />;
  }
  const columns = block.ref.rows[0]?.length ?? 0;
  const spec = block.augmented ? `${"c".repeat(columns - 1)}|c` : "c".repeat(columns);
  const body = block.ref.rows.map((row) => row.join(" & ")).join(" \\\\ ");
  const latex = `\\left(\\begin{array}{${spec}} ${body} \\end{array}\\right)`;
  return <div data-block="matrix" dangerouslySetInnerHTML={{ __html: tex(latex, true) }} />;
}

export function Spike() {
  const [state, setState] = useState<EngineState>(engine.getState());
  const [trace, setTrace] = useState<Trace>();
  const [solveMs, setSolveMs] = useState<number>();
  const [selected, setSelected] = useState<string>();

  useEffect(() => {
    const unsubscribe = engine.subscribe(setState);
    engine.start();
    return unsubscribe;
  }, []);

  async function solve() {
    const start = performance.now();
    const result = await engine.solve("spike-systeme", INPUT, { locale: "fr", rounding: 2 });
    setSolveMs(Math.round(performance.now() - start));
    setTrace(result);
    setSelected(undefined);
  }

  function onClick(event: MouseEvent<HTMLDivElement>) {
    const target = (event.target as HTMLElement).closest<HTMLElement>("[data-v]");
    if (target?.dataset["v"]) setSelected(target.dataset["v"]);
  }

  const value = selected && trace ? trace.values[selected] : undefined;
  const readyMs = state.status === "ready" ? state.timings.readyMs : undefined;

  return (
    <main className={styles.page}>
      <h1 className={styles.title}>{t("spike.title")}</h1>
      <div
        className={styles.status}
        data-testid="engine-status"
        data-state={state.status}
        data-timings={state.status === "ready" ? JSON.stringify(state.timings) : undefined}
        data-versions={state.status === "ready" ? JSON.stringify(state.versions) : undefined}
      >
        {state.status === "failed" ? `${t("engine.status.failed")}\n${state.detail}` : t(`engine.status.${state.status}`)}
      </div>
      <button className={styles.button} data-testid="solve" disabled={state.status !== "ready"} onClick={solve}>
        {t("spike.action.solve")}
      </button>
      {trace && (
        <div className={styles.card} data-testid="trace" data-solve-ms={solveMs} onClick={onClick}>
          {trace.blocks.map((block, i) => (
            <BlockView key={i} block={block} trace={trace} />
          ))}
          {trace.steps.map((step) => (
            <section key={step.id} data-step={step.id}>
              {step.blocks.map((block, i) => (
                <BlockView key={i} block={block} trace={trace} />
              ))}
            </section>
          ))}
          <BlockView block={trace.conclusion} trace={trace} />
          {readyMs !== undefined && solveMs !== undefined && (
            <p className={styles.status}>{t("spike.timing", { ready: readyMs, solve: solveMs })}</p>
          )}
        </div>
      )}
      {value && (
        <aside className={styles.provenance} data-testid="provenance" data-produced-by={value.producedBy ?? ""}>
          <strong>{t("spike.provenance.title")}</strong>
          <p>{t("spike.provenance.body", { latex: value.latex, step: value.producedBy ?? "" })}</p>
        </aside>
      )}
    </main>
  );
}

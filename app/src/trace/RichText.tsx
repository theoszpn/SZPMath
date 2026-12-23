// Sentences. A sentence is an i18n key with parameters (TextRef): the French template holds
// {{placeholders}} filled from the parameters and [[shown text|concept-id]] links to the
// glossary. Glossary texts use the same links, and $...$ for mathematics.
import { Fragment, type ReactNode } from "react";
import { ConceptLink, InlineMath, ValueChip } from "../components/math/tex";
import type { Param, TextRef } from "../engine/protocol";
import { agree, frenchSpaces, template } from "../i18n";
import { useTrace } from "./context";

const PIECES = /(\{\{\w+\}\}|\[\[[^\]|]+\|[^\]]+\]\]|\$[^$]+\$)/g;

function Pieces({ source, params }: { source: string; params: Record<string, Param> }) {
  const { trace, onValue, onConcept, mouseOnly } = useTrace();
  const out: ReactNode[] = source.split(PIECES).map((piece, i) => {
    if (piece.startsWith("{{")) {
      const param = params[piece.slice(2, -2)];
      if (!param) return null;
      if ("latex" in param) return <InlineMath key={i} latex={param.latex} />;
      if ("value" in param) {
        const value = trace?.values[param.value];
        return value ? <ValueChip key={i} mouseOnly={mouseOnly} valueId={value.id} latex={value.latex} onClick={onValue ? (id) => onValue(id) : undefined} /> : null;
      }
      return <Fragment key={i}>{param.plain}</Fragment>;
    }
    if (piece.startsWith("[[")) {
      const [shown, id] = piece.slice(2, -2).split("|") as [string, string];
      return (
        <ConceptLink key={i} mouseOnly={mouseOnly} conceptId={id} onClick={onConcept ? (conceptId) => onConcept(conceptId) : undefined}>
          {shown}
        </ConceptLink>
      );
    }
    if (piece.startsWith("$") && piece.length > 1) return <InlineMath key={i} latex={piece.slice(1, -1)} />;
    return <Fragment key={i}>{frenchSpaces(piece)}</Fragment>;
  });
  return <>{out}</>;
}

/** A sentence of a trace. */
export function RichText({ text }: { text: TextRef }) {
  const { trace } = useTrace();
  const count = text.params["count"];
  const source = agree(template(text.key, count && "plain" in count ? Number(count.plain) : undefined), (name) => {
    const param = text.params[name];
    if (!param) return undefined;
    if ("plain" in param) return param.plain;
    return "latex" in param ? param.latex : trace?.values[param.value]?.latex;
  });
  return <Pieces source={source} params={text.params} />;
}

/** A sentence given by a key and plain string parameters (practice notes): notation is detected. */
export function NoteText({ noteKey, params }: { noteKey: string; params?: Record<string, string> | undefined }) {
  const typed: Record<string, Param> = {};
  for (const [name, value] of Object.entries(params ?? {})) typed[name] = /[\\_^{]/.test(value) ? { latex: value } : { plain: value };
  return <RichText text={{ key: noteKey, params: typed }} />;
}

/** One line from the content files (a glossary entry's short definition): $math$ and [[links|id]], no paragraph. */
export function ContentLine({ source }: { source: string }) {
  return <Pieces source={source} params={{}} />;
}

/** Text from the content files (glossary): paragraphs, $math$ and [[links|id]]. */
export function ContentText({ source }: { source: string }) {
  return (
    <>
      {source.split(/\n\n+/).map((paragraph, i) => (
        <p key={i}>
          <Pieces source={paragraph} params={{}} />
        </p>
      ))}
    </>
  );
}

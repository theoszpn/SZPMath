// The glossary: every key word of an explanation has an entry (SPEC §8.4). Entries are data.
import algebre from "../../content/fr/glossary/algebre.json";

export interface GlossaryEntry {
  id: string;
  term: string;
  module: string;
  short: string;
  detail: string;
  example: string;
  related: string[];
}

const raw: Record<string, Omit<GlossaryEntry, "id">> = { ...algebre };

export const glossary: GlossaryEntry[] = Object.entries(raw)
  .map(([id, entry]) => ({ id, ...entry }))
  .sort((a, b) => a.term.localeCompare(b.term, "fr"));

export function concept(id: string): GlossaryEntry | undefined {
  const entry = raw[id];
  return entry ? { id, ...entry } : undefined;
}

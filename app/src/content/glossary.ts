// The glossary: every key word of an explanation has an entry (SPEC §8.4). Entries are data.
import conceptPages from "virtual:concept-pages";
import { findPage, visiblePages, type PageEntry } from "../curriculum/registry";

export interface GlossaryEntry {
  id: string;
  term: string;
  module: string;
  short: string;
  detail: string;
  example: string;
  related: string[];
}

// Every file of content/fr/glossary is loaded: adding entries never edits this file.
const files = import.meta.glob<Record<string, Omit<GlossaryEntry, "id">>>("../../content/fr/glossary/*.json", { eager: true, import: "default" });
const raw: Record<string, Omit<GlossaryEntry, "id">> = Object.assign({}, ...Object.values(files));

export const glossary: GlossaryEntry[] = Object.entries(raw)
  .map(([id, entry]) => ({ id, ...entry }))
  .sort((a, b) => a.term.localeCompare(b.term, "fr"));

export function concept(id: string): GlossaryEntry | undefined {
  const entry = raw[id];
  return entry ? { id, ...entry } : undefined;
}

/** The pages that use a concept, in the order of the curriculum. */
export function pagesUsing(id: string): PageEntry[] {
  const keys = conceptPages[id] ?? [];
  const pages = keys.map((key) => findPage(...(key.split("/") as [string, string]))).filter((page): page is PageEntry => Boolean(page));
  return pages.sort((a, b) => visiblePages.indexOf(a) - visiblePages.indexOf(b));
}

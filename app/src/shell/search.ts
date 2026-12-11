// Local search over the registry. Glossary terms and formula sheets join the index as they are written.
import { moduleTitleKey, pageKeywordsKey, pagePath, pageTitleKey, visibleModules, visiblePages, type ModuleId } from "../curriculum/registry";
import { t } from "../i18n";

export interface SearchResult {
  kind: "page" | "module";
  title: string;
  context: string;
  module: ModuleId;
  path: string;
}

const fold = (text: string) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

const index = [
  ...visiblePages.map((p) => ({
    result: { kind: "page", title: t(pageTitleKey(p)), context: t(moduleTitleKey(p.module)), module: p.module, path: pagePath(p) } as SearchResult,
    haystack: fold([t(pageTitleKey(p)), t(pageKeywordsKey(p)), t(moduleTitleKey(p.module))].join(" ")),
    title: fold(t(pageTitleKey(p))),
  })),
  ...visibleModules.map((m) => ({
    result: { kind: "module", title: t(moduleTitleKey(m.id)), context: t(`${moduleTitleKey(m.id)}.summary`), module: m.id, path: `/m/${m.id}` } as SearchResult,
    haystack: fold(t(moduleTitleKey(m.id))),
    title: fold(t(moduleTitleKey(m.id))),
  })),
];

export function search(query: string, limit = 8): SearchResult[] {
  const words = fold(query).split(/\s+/).filter(Boolean);
  if (words.length === 0) return [];
  return index
    .filter((entry) => words.every((word) => entry.haystack.includes(word)))
    .sort((a, b) => Number(b.title.startsWith(words[0]!)) - Number(a.title.startsWith(words[0]!)) || Number(b.title.includes(words[0]!)) - Number(a.title.includes(words[0]!)))
    .slice(0, limit)
    .map((entry) => entry.result);
}

// Local search (SPEC §8.8): pages, modules, glossary terms and formula sheets, from an index
// built once from the registry and the content files. Accents and case are ignored.
import { FORMULAS_PARAM, formulaSheets } from "../content/formulas";
import { glossary } from "../content/glossary";
import { moduleTitleKey, pageKeywordsKey, pagePath, pageTitleKey, visibleModules, visiblePages, type ModuleId } from "../curriculum/registry";
import { t } from "../i18n";

export type SearchKind = "page" | "module" | "term" | "formula";

export interface SearchResult {
  kind: SearchKind;
  title: string;
  context: string;
  module: ModuleId;
  path: string;
}

export interface SearchGroup {
  kind: SearchKind;
  results: SearchResult[];
}

/** The order of the groups and how many results each one shows. */
const GROUPS: [SearchKind, number][] = [["page", 5], ["module", 2], ["term", 5], ["formula", 3]];

export const fold = (text: string) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
/** Content text without its markup: `[[shown|concept]]` links and `$…$` mathematics. */
const plain = (text: string) => text.replace(/\[\[([^\]|]+)\|[^\]]+\]\]/g, "$1").replace(/\$[^$]*\$/g, " ");

interface Entry {
  result: SearchResult;
  title: string;
  haystack: string;
}

const entry = (result: SearchResult, ...more: string[]): Entry => ({ result, title: fold(result.title), haystack: fold([result.title, ...more].join(" ")) });

const index: Entry[] = [
  ...visiblePages.map((p) => entry({ kind: "page", title: t(pageTitleKey(p)), context: t(moduleTitleKey(p.module)), module: p.module, path: pagePath(p) }, t(pageKeywordsKey(p)), t(moduleTitleKey(p.module)))),
  ...visibleModules.map((m) => entry({ kind: "module", title: t(moduleTitleKey(m.id)), context: t(`${moduleTitleKey(m.id)}.summary`), module: m.id, path: `/m/${m.id}` })),
  ...glossary.map((g) => entry({ kind: "term", title: g.term, context: t(moduleTitleKey(g.module as ModuleId)), module: g.module as ModuleId, path: `/glossaire/${g.id}` }, plain(g.short))),
  ...visiblePages.flatMap((p) => {
    const sheet = formulaSheets[p.id];
    if (!sheet) return [];
    const words = sheet.sections.flatMap((section) => [section.title, ...section.rows.flatMap((row) => [row.label, row.text ?? ""])]);
    return [entry({ kind: "formula", title: sheet.title, context: t(pageTitleKey(p)), module: p.module, path: `${pagePath(p)}?${FORMULAS_PARAM}=1` }, plain(words.join(" ")))];
  }),
];

/** How well an entry answers: its title starts with the query, contains it, or only its other words do. */
function score(item: Entry, words: string[]): number {
  if (!words.every((word) => item.haystack.includes(word))) return 0;
  if (item.title.startsWith(words[0]!)) return 3;
  return words.every((word) => item.title.includes(word)) ? 2 : 1;
}

/** The results by kind, best first inside each group; groups without a result are left out. */
export function search(query: string): SearchGroup[] {
  const words = fold(query).split(/\s+/).filter(Boolean);
  if (words.length === 0) return [];
  const found = index.map((item) => ({ item, score: score(item, words) })).filter((x) => x.score > 0);
  return GROUPS.map(([kind, limit]) => ({
    kind,
    results: found
      .filter((x) => x.item.result.kind === kind)
      .sort((a, b) => b.score - a.score)
      .slice(0, limit)
      .map((x) => x.item.result),
  })).filter((group) => group.results.length > 0);
}

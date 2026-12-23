// Unit tests of the logic behind the home page, the statistics page, the search and the update notice.
import { describe, expect, it } from "vitest";
import { glossary, pagesUsing } from "../src/content/glossary";
import { pagePurposeKey, visiblePages } from "../src/curriculum/registry";
import type { AttemptRecord } from "../src/platform/storage";
import { search } from "../src/shell/search";
import { byModule, byPage, sessions, suggestion, summarise, trend, weakestConcepts, weeklyActivity } from "../src/state/statistics";
import { hasKey } from "../src/i18n";

const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;
/** A Wednesday at noon, local time. */
const NOW = new Date(2026, 11, 16, 12).getTime();

function attempt(page: string, ok: boolean, at: number, extra: Partial<AttemptRecord> = {}): AttemptRecord {
  return { page, kind: "q", concepts: [], verdict: ok ? "correct" : "incorrect", helped: false, first: true, at, ...extra };
}

describe("practice statistics", () => {
  it("summarises answers, success and first-try rate", () => {
    const list = [
      attempt("algebre/pivot-gauss", false, 1),
      attempt("algebre/pivot-gauss", true, 2, { first: false }),
      attempt("algebre/pivot-gauss", true, 3),
      attempt("algebre/pivot-gauss", true, 4, { verdict: "valid-alternative" }),
    ];
    expect(summarise(list)).toEqual({ answered: 4, success: 0.75, firstTry: 2 / 3 });
    expect(summarise([])).toEqual({ answered: 0, success: 0, firstTry: null });
  });
  it("reads records made before the first-answer flag existed", () => {
    const old = [attempt("a/b", true, 1, { first: undefined }), attempt("a/b", true, 2, { first: undefined, helped: true })];
    expect(summarise(old).firstTry).toBe(1);
  });
  it("groups by page and by module", () => {
    const list = [attempt("algebre/inverse", true, 1), attempt("algebre/cramer", false, 2), attempt("analyse/limites", true, 3)];
    expect(byPage(list).map((s) => s.key).sort()).toEqual(["algebre/cramer", "algebre/inverse", "analyse/limites"]);
    const algebre = byModule(list).find((s) => s.key === "algebre")!;
    expect(algebre).toMatchObject({ answered: 2, success: 0.5, last: 2 });
  });
  it("gives a trend only with enough answers", () => {
    const run = (verdicts: boolean[]) => verdicts.map((ok, i) => attempt("a/b", ok, i));
    expect(trend(run([true, false, true]))).toBeNull();
    expect(trend(run([...Array(10).fill(false), ...Array(10).fill(true)]))).toBe("up");
    expect(trend(run([...Array(10).fill(true), ...Array(10).fill(false)]))).toBe("down");
    expect(trend(run(Array(20).fill(true)))).toBe("flat");
  });
  it("lists the weakest concepts with the pages where they were missed", () => {
    const list = [
      attempt("algebre/pivot-gauss", false, 1, { concepts: ["pivot"] }),
      attempt("algebre/inverse", false, 2, { concepts: ["pivot", "inverse"] }),
      attempt("algebre/inverse", false, 3, { concepts: ["pivot"] }),
      attempt("algebre/inverse", true, 4, { concepts: ["pivot"] }),
      attempt("algebre/inverse", true, 5, { concepts: ["rang"] }),
      attempt("algebre/inverse", true, 6, { concepts: ["rang"] }),
      attempt("algebre/inverse", true, 7, { concepts: ["rang"] }),
    ];
    expect(weakestConcepts(list)).toEqual([{ id: "pivot", answered: 4, success: 0.25, firstTry: 0.25, pages: ["algebre/inverse", "algebre/pivot-gauss"] }]);
  });
  it("counts answers per week, the current week last", () => {
    const list = [attempt("a/b", true, NOW), attempt("a/b", false, NOW - DAY), attempt("a/b", true, NOW - 7 * DAY), attempt("a/b", true, NOW - 100 * DAY)];
    const weeks = weeklyActivity(list, NOW);
    expect(weeks).toHaveLength(8);
    expect(weeks[7]).toMatchObject({ answered: 2, correct: 1 });
    expect(weeks[6]).toMatchObject({ answered: 1, correct: 1 });
    expect(new Date(weeks[7]!.start).getDay()).toBe(1);
    expect(weeks.reduce((sum, week) => sum + week.answered, 0)).toBe(3);
  });
  it("cuts sessions at a change of page or after half an hour", () => {
    const list = [
      attempt("a/b", true, NOW),
      attempt("a/b", false, NOW + 5 * MINUTE),
      attempt("a/c", true, NOW + 6 * MINUTE),
      attempt("a/c", true, NOW + 50 * MINUTE),
    ];
    expect(sessions(list)).toEqual([
      { page: "a/c", start: NOW + 50 * MINUTE, answered: 1, correct: 1 },
      { page: "a/c", start: NOW + 6 * MINUTE, answered: 1, correct: 1 },
      { page: "a/b", start: NOW, answered: 2, correct: 1 },
    ]);
  });
  it("suggests the weakest page, then one opened but not practised, then the next one", () => {
    const pages = ["algebre/a", "algebre/b", "analyse/c"];
    expect(suggestion([], [], pages)).toBeNull();
    expect(suggestion([], ["analyse/c", "algebre/unknown"], pages)).toEqual({ page: "analyse/c", reason: "untried" });
    const weak = [attempt("algebre/a", false, 1), attempt("algebre/a", false, 2), attempt("algebre/a", true, 3)];
    expect(suggestion(weak, ["analyse/c"], pages)).toEqual({ page: "algebre/a", reason: "weak" });
    const good = [attempt("algebre/a", true, 1), attempt("algebre/a", true, 2), attempt("algebre/a", true, 3)];
    expect(suggestion(good, ["algebre/a"], pages)).toEqual({ page: "algebre/b", reason: "next" });
    const all = pages.map((page, i) => attempt(page, true, i));
    expect(suggestion(all, [], pages)).toBeNull();
  });
});

describe("search", () => {
  const kinds = (query: string) => search(query).map((group) => group.kind);
  it("ignores accents and case, and groups the results by kind", () => {
    const groups = search("DETERMINANT");
    expect(groups.map((g) => g.kind)).toEqual(["page", "term", "formula"]);
    expect(groups[0]!.results[0]).toMatchObject({ path: "/m/algebre/determinant", title: "Déterminant" });
    expect(groups[2]!.results[0]!.path).toBe("/m/algebre/determinant?formulaire=1");
  });
  it("finds glossary entries by their term and leads to the entry", () => {
    const term = search("systeme echelonne").find((g) => g.kind === "term")!.results[0]!;
    expect(term.path).toMatch(/^\/glossaire\//);
    expect(glossary.some((entry) => `/glossaire/${entry.id}` === term.path)).toBe(true);
  });
  it("finds a formula sheet by a word of one of its rows", () => {
    expect(kinds("triangulaire")).toContain("formula");
  });
  it("finds modules, and nothing for an empty or unknown query", () => {
    expect(kinds("probabilites")).toContain("module");
    expect(search("  ")).toEqual([]);
    expect(search("zzzqqq")).toEqual([]);
  });
  it("puts a title that starts with the query first", () => {
    expect(search("limite")[0]!.results[0]!.title).toBe("Limites");
  });
});

describe("pages that use a concept", () => {
  it("are read from the page's own strings and solver", () => {
    const pivot = glossary.find((entry) => entry.term === "Pivot")!;
    expect(pagesUsing(pivot.id).map((page) => page.id)).toContain("pivot-gauss");
  });
  it("cover most of the glossary and only name pages of the registry", () => {
    const used = glossary.filter((entry) => pagesUsing(entry.id).length > 0);
    expect(used.length).toBeGreaterThan(glossary.length * 0.8);
    for (const entry of glossary) for (const page of pagesUsing(entry.id)) expect(visiblePages).toContain(page);
  });
});

describe("finding a page", () => {
  it("has a sentence for every page", () => {
    expect(visiblePages.filter((page) => !hasKey(pagePurposeKey(page))).map((page) => page.id)).toEqual([]);
  });
  it("answers the verb a student would type", () => {
    const first = (query: string) => search(query).find((group) => group.kind === "page")?.results[0]?.path;
    expect(first("résoudre")).toBe("/m/algebre/pivot-gauss");
    expect(first("resoudre une equation")).toBe("/m/algebre/pivot-gauss");
    expect(first("inverser")).toBe("/m/algebre/inverse");
    expect(first("calculer l’inverse")).toBe("/m/algebre/inverse");
    expect(first("dériver")).toBe("/m/analyse/derivation");
    expect(first("intégrer")).toBe("/m/analyse/integrales");
    expect(first("comparer deux groupes")).toBe("/m/stat-inferentielle/deux-echantillons");
  });
});

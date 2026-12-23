// The curriculum registry: the single declaration of modules and pages (SPEC §2.2).
// Navigation, home, search and statistics read only this file.
// `year` is data only: the interface never filters or groups by year.

export type ModuleId = "algebre" | "analyse" | "stat-descriptive" | "probabilites" | "stat-inferentielle" | "optimisation" | "modeles-apprentissage";
export type PageType = "solver" | "data" | "visual";
export type PageLabel = "hors-programme" | "bonus";

export interface PageEntry {
  id: string;
  module: ModuleId;
  type: PageType;
  year: 1 | 2;
  labels?: PageLabel[];
  /** `v2` pages are part of this release; `later` pages are declared but hidden. */
  scope: "v2" | "later";
  /** True once the page is built; until then it shows the under-construction state. */
  ready: boolean;
}

export interface ModuleEntry {
  id: ModuleId;
  icon: "grid" | "wave" | "bars" | "dice" | "flask" | "target" | "network";
}

export const MODULES: ModuleEntry[] = [
  { id: "algebre", icon: "grid" },
  { id: "analyse", icon: "wave" },
  { id: "stat-descriptive", icon: "bars" },
  { id: "probabilites", icon: "dice" },
  { id: "stat-inferentielle", icon: "flask" },
  { id: "optimisation", icon: "target" },
  { id: "modeles-apprentissage", icon: "network" },
];

const page = (module: ModuleId, id: string, extra: Partial<PageEntry> = {}): PageEntry => ({
  id,
  module,
  type: "solver",
  year: 1,
  scope: "v2",
  ready: false,
  ...extra,
});

export const PAGES: PageEntry[] = [
  page("algebre", "calcul-matriciel", { ready: true }),
  page("algebre", "pivot-gauss", { ready: true }),
  page("algebre", "determinant", { ready: true }),
  page("algebre", "inverse", { ready: true }),
  page("algebre", "cramer", { ready: true }),
  page("algebre", "sous-espaces", { ready: true }),
  page("algebre", "familles-vecteurs", { ready: true }),
  page("algebre", "applications-lineaires", { labels: ["bonus"], ready: true }),
  page("algebre", "diagonalisation", { ready: true }),
  page("algebre", "transformations", { type: "visual", ready: true }),

  page("analyse", "traceur", { type: "visual", ready: true }),
  page("analyse", "derivation", { ready: true }),
  page("analyse", "etude-fonction", { ready: true }),
  page("analyse", "convexite", { ready: true }),
  page("analyse", "limites", { ready: true }),
  page("analyse", "continuite", { ready: true }),
  page("analyse", "integrales", { labels: ["hors-programme"], ready: true }),
  page("analyse", "descente-gradient", { ready: true }),
  page("analyse", "plusieurs-variables", { ready: true }),
  page("analyse", "points-critiques", { ready: true }),

  page("stat-descriptive", "tableaux-graphiques", { type: "data", ready: true }),
  page("stat-descriptive", "tendance-centrale", { type: "data", ready: true }),
  page("stat-descriptive", "dispersion", { type: "data", ready: true }),
  page("stat-descriptive", "forme", { type: "data", ready: true }),
  page("stat-descriptive", "correlation-regression", { type: "data", ready: true }),

  page("probabilites", "denombrement", { ready: true }),
  page("probabilites", "variable-discrete", { type: "data", ready: true }),
  page("probabilites", "lois-discretes", { ready: true }),
  page("probabilites", "lois-continues", { ready: true }),
  page("probabilites", "khi2-student-fisher", { ready: true }),
  page("probabilites", "moyenne-echantillon", { ready: true }),

  page("stat-inferentielle", "estimation", { type: "data", ready: true }),
  page("stat-inferentielle", "tests-conformite", { ready: true }),
  page("stat-inferentielle", "deux-echantillons", { ready: true, type: "data" }),
  page("stat-inferentielle", "normalite", { type: "data", ready: true }),
  page("stat-inferentielle", "khi2-adequation", { type: "data", ready: true }),
  page("stat-inferentielle", "khi2-independance", { type: "data", ready: true }),
  page("stat-inferentielle", "anova", { type: "data", ready: true }),

  page("optimisation", "modelisation", { year: 2, ready: true }),
  page("optimisation", "programmation-lineaire", { year: 2, ready: true }),
  page("optimisation", "prix-fictifs", { year: 2, ready: true }),
  page("optimisation", "sans-contrainte", { year: 2, ready: true }),
  page("optimisation", "descente-gradient-2d", { year: 2, ready: true }),
  page("optimisation", "lagrange", { year: 2, ready: true }),

  page("modeles-apprentissage", "regression-simple", { year: 2, type: "data", ready: true }),
  page("modeles-apprentissage", "regression-multiple", { year: 2, type: "data", ready: true }),
  page("modeles-apprentissage", "qualite-modeles", { year: 2, type: "data", ready: true }),
  page("modeles-apprentissage", "inference-regression", { year: 2, type: "data", labels: ["bonus"], ready: true }),
  page("modeles-apprentissage", "matrice-confusion", { year: 2, type: "data", ready: true }),
  page("modeles-apprentissage", "regression-logistique", { year: 2, type: "data", ready: true }),
  page("modeles-apprentissage", "descente-gradient-logistique", { year: 2, type: "data", ready: true }),
  page("modeles-apprentissage", "bayes-naif", { year: 2, type: "data", labels: ["bonus"], ready: true }),
  page("modeles-apprentissage", "arbres-decision", { year: 2, type: "data", labels: ["bonus"], ready: true }),
];

/** Pages shown in the interface. */
export const visiblePages = PAGES.filter((p) => p.scope === "v2");
/** Modules that have at least one visible page. */
export const visibleModules = MODULES.filter((m) => visiblePages.some((p) => p.module === m.id));

export const pagesOf = (module: ModuleId): PageEntry[] => visiblePages.filter((p) => p.module === module);
export const findPage = (module: string | undefined, id: string | undefined): PageEntry | undefined => visiblePages.find((p) => p.module === module && p.id === id);
export const pagePath = (p: Pick<PageEntry, "module" | "id">): string => `/m/${p.module}/${p.id}`;
export const pageTitleKey = (p: Pick<PageEntry, "module" | "id">): string => `page.${p.module}.${p.id}`;
export const moduleTitleKey = (id: ModuleId): string => `module.${id}`;
/** Extra search words for a page live in the locale, under this key. */
/** One sentence saying what the page does, shown under its title and in the search results. */
export const pagePurposeKey = (p: Pick<PageEntry, "module" | "id">): string => `purpose.${p.module}.${p.id}`;
export const pageKeywordsKey = (p: Pick<PageEntry, "module" | "id">): string => `keywords.${p.module}.${p.id}`;

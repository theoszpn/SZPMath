// Formula sheets (SPEC §8.5) are data in content/fr/formulas/<page>.json; every file there is loaded.

export interface FormulaSheetData {
  title: string;
  sections: { title: string; rows: { label: string; formula?: string; text?: string }[]; note?: string }[];
}

const files = import.meta.glob<FormulaSheetData>("../../content/fr/formulas/*.json", { eager: true, import: "default" });
/** The sheets, by the id of their page. */
export const formulaSheets: Record<string, FormulaSheetData> = Object.fromEntries(Object.entries(files).map(([path, sheet]) => [path.slice(path.lastIndexOf("/") + 1, -".json".length), sheet]));

/** In the address of a page: opens its formula sheet (used by the search). */
export const FORMULAS_PARAM = "formulaire";

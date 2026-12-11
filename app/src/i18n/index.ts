// Every user-facing string is resolved here from a key. No French text lives in code.
// Every file of locales/fr is loaded: adding a module's strings never edits this file.
const files = import.meta.glob<Record<string, string>>("../../locales/fr/*.json", { eager: true, import: "default" });
const strings: Record<string, string> = Object.assign({}, ...Object.values(files));

export function t(key: string, params: Record<string, string | number> = {}): string {
  const count = params["count"];
  const singular = typeof count === "number" && count < 2 ? strings[`${key}.one`] : undefined;
  const template = singular ?? strings[key];
  if (template === undefined) return `⟦${key}⟧`;
  return template.replace(/\{\{(\w+)\}\}/g, (_, name: string) => String(params[name] ?? ""));
}

/** The raw template of a key, placeholders and concept links intact (for rich rendering). */
export function template(key: string, count?: number): string {
  const singular = count !== undefined && count < 2 ? strings[`${key}.one`] : undefined;
  return singular ?? strings[key] ?? `⟦${key}⟧`;
}

export function hasKey(key: string): boolean {
  return key in strings;
}

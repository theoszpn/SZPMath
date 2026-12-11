// Every user-facing string is resolved here from a key. No French text lives in code.
import common from "../../locales/fr/common.json";
import nav from "../../locales/fr/nav.json";
import searchWords from "../../locales/fr/search.json";
import ui from "../../locales/fr/ui.json";

const strings: Record<string, string> = { ...common, ...nav, ...searchWords, ...ui };

export function t(key: string, params: Record<string, string | number> = {}): string {
  const count = params["count"];
  const singular = typeof count === "number" && count < 2 ? strings[`${key}.one`] : undefined;
  const template = singular ?? strings[key];
  if (template === undefined) return `⟦${key}⟧`;
  return template.replace(/\{\{(\w+)\}\}/g, (_, name: string) => String(params[name] ?? ""));
}

export function hasKey(key: string): boolean {
  return key in strings;
}

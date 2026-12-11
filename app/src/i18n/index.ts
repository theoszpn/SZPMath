// Every user-facing string is resolved here from a key. No French text lives in code.
import common from "../../locales/fr/common.json";

const strings: Record<string, string> = { ...common };

export function t(key: string, params: Record<string, string | number> = {}): string {
  const template = strings[key];
  if (template === undefined) return `⟦${key}⟧`;
  return template.replace(/\{\{(\w+)\}\}/g, (_, name: string) => String(params[name] ?? ""));
}

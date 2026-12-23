// Every user-facing string is resolved here from a key. No French text lives in code.
// Every file of locales/fr is loaded: adding a module's strings never edits this file.
const files = import.meta.glob<Record<string, string>>("../../locales/fr/*.json", { eager: true, import: "default" });
/**
 * French typography: a non-breaking space before ":" and "»" and after "«", a narrow one before ";", "?" and "!",
 * so a line never starts with a lone punctuation mark. Applied once to every template, outside the maths
 * (`$...$`), so the locale files stay easy to write.
 */
export function frenchSpaces(text: string): string {
  return text
    .split(/(\$[^$]*\$)/)
    .map((part, i) => (i % 2 === 1 ? part : part.replace(/ ([;?!])/g, "\u202f$1").replace(/ ([:»])/g, "\u00a0$1").replace(/« /g, "«\u00a0")))
    .join("");
}

const strings: Record<string, string> = Object.fromEntries(Object.entries(Object.assign({}, ...Object.values(files)) as Record<string, string>).map(([key, value]) => [key, frenchSpaces(value)]));

// `{{k|objet|objets}}` writes the word that agrees with the parameter `k`; the number itself is `{{k}}`.
const AGREEMENT = /\{\{(\w+)\|([^{}|]*)\|([^{}|]*)\}\}/g;

/** The words of a template agreed with their numbers. In French what is below two is singular. */
export function agree(source: string, amount: (name: string) => string | number | undefined): string {
  return source.replace(AGREEMENT, (_, name: string, one: string, many: string) => {
    const value = Number(String(amount(name) ?? "?").replace(/[{}\s]/g, "").replace(",", "."));
    return Math.abs(value) < 2 ? one : many;
  });
}

export function t(key: string, params: Record<string, string | number> = {}): string {
  const count = params["count"];
  const singular = typeof count === "number" && count < 2 ? strings[`${key}.one`] : undefined;
  const template = singular ?? strings[key];
  if (template === undefined) return `⟦${key}⟧`;
  return agree(template, (name) => params[name]).replace(/\{\{(\w+)\}\}/g, (_, name: string) => String(params[name] ?? ""));
}

/** The raw template of a key, placeholders and concept links intact (for rich rendering). */
export function template(key: string, count?: number): string {
  const singular = count !== undefined && count < 2 ? strings[`${key}.one`] : undefined;
  return singular ?? strings[key] ?? `⟦${key}⟧`;
}

export function hasKey(key: string): boolean {
  return key in strings;
}

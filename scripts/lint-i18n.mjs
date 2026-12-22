// Fails when user-facing text lives in code instead of app/locales (CLAUDE.md rule 6),
// or when a key used in code has no French string.
// The gallery (a review tool for the author) and vendored code are not checked.
import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SKIP = [`gallery${path.sep}`, `vendor${path.sep}`];
const strings = {};
const problems = [];
const origin = {};
for (const file of readdirSync(path.join(root, "app/locales/fr"))) {
  const content = JSON.parse(readFileSync(path.join(root, "app/locales/fr", file), "utf8"));
  // A key defined in two files silently shows the last one: two pages shared the prefix "tc.".
  for (const key of Object.keys(content)) {
    if (key in origin) problems.push(`app/locales/fr/${file}  key "${key}" is also defined in ${origin[key]}`);
    origin[key] = file;
  }
  Object.assign(strings, content);
}

const JSX_TEXT = />\s*([^<>{}]*[A-Za-zÀ-ÿ]{2}[^<>{}]*)\s*</;
const ATTRIBUTE = /\b(?:label|title|placeholder|aria-label|alt)="([^"]*[A-Za-zÀ-ÿ][^"]*)"/;
const ACCENTED = /["'`][^"'`]*[À-ÖØ-öø-ÿ][^"'`]*["'`]/;
const KEY = /\bt\(\s*"([^"]+)"/g;

function walk(dir, visit) {
  for (const name of readdirSync(dir)) {
    const file = path.join(dir, name);
    if (statSync(file).isDirectory()) {
      if (!["node_modules", "__pycache__", ".venv", "tests"].includes(name)) walk(file, visit);
    } else visit(file);
  }
}

walk(path.join(root, "app/src"), (file) => {
  if (!/\.tsx?$/.test(file) || SKIP.some((skip) => file.includes(skip))) return;
  const rel = path.relative(root, file);
  const source = readFileSync(file, "utf8");
  for (const match of source.matchAll(KEY)) if (!(match[1] in strings)) problems.push(`${rel}  missing French string for key "${match[1]}"`);
  source.split("\n").forEach((line, i) => {
    const code = line.replace(/\/\/.*$/, "").replace(/\/\*.*?\*\//g, "");
    if (/^\s*(\*|\/\*|import |export type|type |interface )/.test(code)) return;
    const hit = (file.endsWith(".tsx") && (JSX_TEXT.exec(code)?.[1] ?? ATTRIBUTE.exec(code)?.[1])) || ACCENTED.exec(code)?.[0];
    // Only prose counts: code fragments caught between ">" and "<" contain operators or brackets.
    if (hit && /^["'`]?[A-Za-zÀ-ÿ0-9 ,.'’!?:«»%-]+["'`]?$/.test(hit.trim()) && !/\?\.|\.\w/.test(hit)) problems.push(`${rel}:${i + 1}  text in code: ${hit.trim().slice(0, 70)}`);
  });
});

walk(path.join(root, "core/szpmath_core"), (file) => {
  if (!file.endsWith(".py")) return;
  readFileSync(file, "utf8").split("\n").forEach((line, i) => {
    const code = line.replace(/#.*$/, "");
    if (/["'][^"']*[À-ÖØ-öø-ÿ][^"']*["']/.test(code) && !/_REPLACEMENTS|"[×·÷−–√π∞²³≤≥]"/.test(code)) problems.push(`${path.relative(root, file)}:${i + 1}  text in a solver: ${line.trim().slice(0, 70)}`);
  });
});

if (problems.length) {
  console.error(`lint-i18n: ${problems.length} problem(s)\n` + problems.join("\n"));
  process.exit(1);
}
console.log(`lint-i18n: ok (${Object.keys(strings).length} strings)`);

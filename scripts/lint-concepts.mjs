// Fails when an explanation names a concept the glossary does not define (CLAUDE.md rule 3):
// - every [[shown text|concept-id]] link in the French strings, the glossary and the examples,
// - every concept id a solver attaches to a step,
// - every "related" id of a glossary entry.
// Also checks that each glossary entry is complete and belongs to a known module.
import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const problems = [];
const read = (file) => readFileSync(file, "utf8");
const json = (file) => JSON.parse(read(file));
const rel = (file) => path.relative(root, file).replaceAll(path.sep, "/");

function walk(dir, visit) {
  for (const name of readdirSync(dir)) {
    const file = path.join(dir, name);
    if (statSync(file).isDirectory()) {
      if (!["node_modules", "__pycache__", ".venv", "tests"].includes(name)) walk(file, visit);
    } else visit(file);
  }
}

// The glossary.
const glossaryDir = path.join(root, "app/content/fr/glossary");
const modules = new Set([...read(path.join(root, "app/src/curriculum/registry.ts")).matchAll(/\bid: "([a-z-]+)", icon:/g)].map((m) => m[1]));
const entries = {};
for (const name of readdirSync(glossaryDir)) {
  const file = path.join(glossaryDir, name);
  for (const [id, entry] of Object.entries(json(file))) {
    if (entries[id]) problems.push(`${rel(file)}: "${id}" is defined twice`);
    entries[id] = { file, entry };
    for (const field of ["term", "module", "short", "detail", "example"]) {
      if (typeof entry[field] !== "string" || !entry[field].trim()) problems.push(`${rel(file)}: "${id}" has no ${field}`);
    }
    if (!Array.isArray(entry.related)) problems.push(`${rel(file)}: "${id}" has no related list`);
    if (modules.size > 0 && !modules.has(entry.module)) problems.push(`${rel(file)}: "${id}" names the unknown module "${entry.module}"`);
  }
}
const known = (id) => Object.hasOwn(entries, id);
for (const [id, { file, entry }] of Object.entries(entries)) {
  for (const other of entry.related ?? []) if (!known(other)) problems.push(`${rel(file)}: "${id}" relates to the unknown concept "${other}"`);
}

// Links in every French text.
const LINK = /\[\[[^\]|]+\|([^\]]+)\]\]/g;
let links = 0;
for (const dir of ["app/locales/fr", "app/content/fr"]) {
  walk(path.join(root, dir), (file) => {
    if (!file.endsWith(".json")) return;
    for (const match of read(file).matchAll(LINK)) {
      links += 1;
      if (!known(match[1])) problems.push(`${rel(file)}: link to the unknown concept "${match[1]}"`);
    }
  });
}

// Concepts attached to steps by the solvers.
let attached = 0;
// Two writings: `step.concepts = ["a", "b"]` and `step.concept("a", "b")`.
walk(path.join(root, "core/szpmath_core"), (file) => {
  if (!file.endsWith(".py")) return;
  for (const match of read(file).matchAll(/\bconcepts\s*=\s*\[([^\]]*)\]|\.concept\(([^)]*)\)/g)) {
    for (const id of (match[1] ?? match[2]).matchAll(/"([^"]+)"/g)) {
      attached += 1;
      if (!known(id[1])) problems.push(`${rel(file)}: step concept "${id[1]}" is not in the glossary`);
    }
  }
});

if (problems.length > 0) {
  console.error(`lint-concepts: ${problems.length} problem(s)`);
  for (const problem of problems) console.error("  " + problem);
  process.exit(1);
}
console.log(`lint-concepts: ok (${Object.keys(entries).length} entries, ${links} links, ${attached} step concepts)`);

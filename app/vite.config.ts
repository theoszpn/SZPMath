import react from "@vitejs/plugin-react";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { defineConfig, type Plugin } from "vite";

const { version } = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8")) as { version: string };

const here = (relative: string) => fileURLToPath(new URL(relative, import.meta.url));

/**
 * `virtual:concept-pages`: for each glossary concept, the pages ("module/page") that use it
 * (SPEC §8.4). Read at build time from what each page owns: the links of its strings, examples
 * and formula sheet, and the concepts its solver attaches to steps. Nothing is written by hand.
 */
function conceptPages(): Plugin {
  const name = "virtual:concept-pages";
  const LINK = /\[\[[^\]|]+\|([^\]]+)\]\]/g;
  const ATTACHED = /\bconcepts\s*=\s*\[([^\]]*)\]|\.concept\(([^)]*)\)/g;
  const scan = (): Record<string, string[]> => {
    const uses = new Map<string, Set<string>>();
    const add = (concept: string, page: string) => uses.set(concept, (uses.get(concept) ?? new Set()).add(page));
    const moduleOf = new Map<string, string>();
    const solvers = here("../core/szpmath_core/solvers");
    for (const dir of readdirSync(solvers, { withFileTypes: true })) {
      if (!dir.isDirectory() || dir.name.startsWith("_")) continue;
      for (const file of readdirSync(`${solvers}/${dir.name}`)) {
        if (!file.endsWith(".py") || file.startsWith("_")) continue;
        const page = file.slice(0, -3).replaceAll("_", "-");
        const module = dir.name.replaceAll("_", "-");
        moduleOf.set(page, module);
        for (const match of readFileSync(`${solvers}/${dir.name}/${file}`, "utf8").matchAll(ATTACHED)) {
          for (const id of (match[1] ?? match[2] ?? "").matchAll(/"([^"]+)"/g)) add(id[1]!, `${module}/${page}`);
        }
      }
    }
    const links = (file: string, page: string) => {
      if (!existsSync(file)) return;
      for (const match of readFileSync(file, "utf8").matchAll(LINK)) add(match[1]!, page);
    };
    for (const file of readdirSync(here("./locales/fr"))) {
      const [module, page, extension] = file.split(".");
      if (extension === "json" && moduleOf.get(page!) === module) links(here(`./locales/fr/${file}`), `${module}/${page}`);
    }
    for (const [page, module] of moduleOf) {
      for (const kind of ["examples", "formulas"]) links(here(`./content/fr/${kind}/${page}.json`), `${module}/${page}`);
    }
    return Object.fromEntries([...uses.entries()].map(([concept, pages]) => [concept, [...pages].sort()]));
  };
  return {
    name: "szpmath-concept-pages",
    resolveId: (source) => (source === name ? `\0${name}` : undefined),
    load: (id) => (id === `\0${name}` ? `export default ${JSON.stringify(scan())};` : undefined),
  };
}

// Relative base: the same build is served from app:// in Electron and from any path on the web.
export default defineConfig({
  base: "./",
  plugins: [react(), conceptPages()],
  define: { __APP_VERSION__: JSON.stringify(version) },
  worker: { format: "es" },
  build: { target: "es2022", sourcemap: true },
});

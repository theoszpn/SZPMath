// Fails when a raw design value appears outside app/src/design/tokens.css (CLAUDE.md rule 7):
// colours anywhere in app code; pixel sizes and durations in stylesheets.
import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../app/src");
const SKIP = [path.join("design", "tokens.css"), `vendor${path.sep}`];
const COLOUR = /#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?)\(/;
const SIZE = /(?<![\w-])\d*\.?\d+(?:px|rem|ms)\b|(?<![\w-])\d*\.?\d+s\b/;
const problems = [];

function walk(dir) {
  for (const name of readdirSync(dir)) {
    const file = path.join(dir, name);
    if (statSync(file).isDirectory()) walk(file);
    else if (/\.(css|tsx?|mjs)$/.test(name) && !SKIP.some((skip) => file.includes(skip))) check(file);
  }
}

function check(file) {
  const css = file.endsWith(".css");
  readFileSync(file, "utf8").split("\n").forEach((line, i) => {
    const code = css ? line.replace(/url\([^)]*\)/g, "") : line.replace(/\/\/.*$/, "");
    if (COLOUR.test(code)) problems.push(`${path.relative(root, file)}:${i + 1}  colour literal: ${line.trim().slice(0, 90)}`);
    else if (css && SIZE.test(code)) problems.push(`${path.relative(root, file)}:${i + 1}  size or duration literal: ${line.trim().slice(0, 90)}`);
  });
}

walk(root);
if (problems.length) {
  console.error(`lint-tokens: ${problems.length} raw design value(s) outside tokens.css\n` + problems.join("\n"));
  process.exit(1);
}
console.log("lint-tokens: ok");

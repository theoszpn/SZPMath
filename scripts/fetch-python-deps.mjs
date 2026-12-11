// First half of `npm run setup`: copies the Pyodide runtime from node_modules into
// app/public/pyodide and downloads the pinned pure-Python wheels from PyPI (verified by
// sha256) into .cache/wheels. scripts/build_engine_assets.py then turns them into the
// precompiled archives the app ships. At run time the app never touches the network.
import { createHash } from "node:crypto";
import { cp, mkdir, readdir, readFile, writeFile, stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const WHEELS = [
  { name: "mpmath", version: "1.3.0" },
  { name: "sympy", version: "1.14.0" },
];

async function exists(file) {
  try {
    await stat(file);
    return true;
  } catch {
    return false;
  }
}

async function copyPyodide() {
  const from = path.join(root, "node_modules", "pyodide");
  const to = path.join(root, "app", "public", "pyodide");
  await mkdir(to, { recursive: true });
  const keep = (file) =>
    /\.(mjs|js|wasm|zip)$/.test(file) || file === "pyodide-lock.json";
  const skip = (file) => /^console/.test(file) || /\.d\.ts$/.test(file) || /node/i.test(file);
  const copied = [];
  for (const file of await readdir(from)) {
    if (keep(file) && !skip(file)) {
      await cp(path.join(from, file), path.join(to, file));
      copied.push(file);
    }
  }
  const version = JSON.parse(await readFile(path.join(from, "package.json"), "utf8")).version;
  console.log(`pyodide ${version}: ${copied.join(", ")}`);
  return version;
}

async function fetchWheel({ name, version }, dir) {
  const meta = await (await fetch(`https://pypi.org/pypi/${name}/${version}/json`)).json();
  const wheel = meta.urls.find((u) => u.packagetype === "bdist_wheel" && u.filename.endsWith("none-any.whl"));
  if (!wheel) throw new Error(`no pure-Python wheel for ${name} ${version}`);
  const target = path.join(dir, wheel.filename);
  let bytes;
  if (await exists(target)) {
    bytes = await readFile(target);
  } else {
    bytes = Buffer.from(await (await fetch(wheel.url)).arrayBuffer());
  }
  const sha256 = createHash("sha256").update(bytes).digest("hex");
  if (sha256 !== wheel.digests.sha256) throw new Error(`sha256 mismatch for ${wheel.filename}`);
  await writeFile(target, bytes);
  console.log(`${wheel.filename}: ${(bytes.length / 1e6).toFixed(1)} MB, sha256 ok`);
  return { file: wheel.filename, sha256 };
}

const wheelDir = path.join(root, ".cache", "wheels");
await mkdir(wheelDir, { recursive: true });
await copyPyodide();
for (const wheel of WHEELS) await fetchWheel(wheel, wheelDir);

/// <reference lib="webworker" />
// The engine worker: Pyodide + SymPy + szpmath_core, loaded only from bundled assets.
// Nothing but protocol messages (protocol.ts) crosses this boundary.
import type { EngineRequest, EngineResponse, EngineTimings, EngineVersions } from "./protocol";

interface EngineManifest {
  python: string;
  deps: { file: string };
  core: { file: string };
}

interface Pyodide {
  version: string;
  FS: { mkdirTree(path: string): void; writeFile(path: string, data: Uint8Array): void };
  runPythonAsync(code: string): Promise<unknown>;
  globals: { get(name: string): (json: string) => string };
}

const post = (message: EngineResponse) => (self as DedicatedWorkerGlobalScope).postMessage(message);
let handle: ((json: string) => string) | undefined;

async function fetchBuffer(url: string): Promise<ArrayBuffer> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${response.status} ${url}`);
  return response.arrayBuffer();
}

async function init(baseUrl: string): Promise<void> {
  const t0 = performance.now();
  const pyodideUrl = new URL("pyodide/", baseUrl).href;
  const pyUrl = new URL("py/", baseUrl).href;

  const { loadPyodide } = (await import(/* @vite-ignore */ `${pyodideUrl}pyodide.mjs`)) as {
    loadPyodide(options: { indexURL: string }): Promise<Pyodide>;
  };
  const [pyodide, manifest] = await Promise.all([
    loadPyodide({ indexURL: pyodideUrl }),
    fetch(`${pyUrl}engine.json`).then((r) => r.json() as Promise<EngineManifest>),
  ]);
  const t1 = performance.now();

  // The archives hold precompiled bytecode and are imported in place with zipimport.
  const archives = [manifest.deps.file, manifest.core.file];
  const buffers = await Promise.all(archives.map((file) => fetchBuffer(pyUrl + file)));
  pyodide.FS.mkdirTree("/szp");
  archives.forEach((file, i) => pyodide.FS.writeFile(`/szp/${file}`, new Uint8Array(buffers[i]!)));
  await pyodide.runPythonAsync(
    `import sys\n${archives.map((file) => `sys.path.insert(0, "/szp/${file}")`).join("\n")}`,
  );
  const t2 = performance.now();

  // Importing SymPy is the slow part: do it now, and run one solve so the first
  // real request does not pay for lazy imports.
  const versionsJson = (await pyodide.runPythonAsync(`
import json
from szpmath_core import api
api.handle(json.dumps({"type": "solve", "id": 0, "page": "spike-systeme",
                       "input": {"matrix": [["2", "1"], ["1", "3"]], "rhs": ["1", "2"]}}))
handle = api.handle
json.dumps(api.versions())
`)) as string;
  handle = pyodide.globals.get("handle");
  const t3 = performance.now();

  const versions = { ...JSON.parse(versionsJson), pyodide: pyodide.version } as EngineVersions;
  const timings: EngineTimings = {
    readyMs: Math.round(t3 - t0),
    runtimeMs: Math.round(t1 - t0),
    packagesMs: Math.round(t2 - t1),
    importMs: Math.round(t3 - t2),
  };
  post({ type: "ready", versions, timings });
}

self.onmessage = (event: MessageEvent<EngineRequest>) => {
  const request = event.data;
  if (request.type === "init") {
    init(request.baseUrl).catch((error: unknown) =>
      post({ type: "failed", detail: error instanceof Error ? `${error.message}\n${error.stack ?? ""}` : String(error) }),
    );
    return;
  }
  if (!handle) {
    post({ type: "error", id: request.id, kind: "internal", messageKey: "engine.error.internal", params: { detail: "engine not ready" } });
    return;
  }
  post(JSON.parse(handle(JSON.stringify(request))) as EngineResponse);
};

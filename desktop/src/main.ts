// SZPMath desktop shell. Serves the web build over app:// (never file://), with
// context isolation, no node integration, and every external request refused.
import { app, BrowserWindow, dialog, ipcMain, protocol, session } from "electron";
import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";

const APP_ROOT = app.isPackaged
  ? path.join(process.resourcesPath, "app")
  : path.resolve(__dirname, "../../app/dist");
const ORIGIN = "app://szpmath";

const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".map": "application/json; charset=utf-8",
  ".wasm": "application/wasm",
  ".zip": "application/zip",
  ".whl": "application/zip",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
  ".woff": "font/woff",
  ".ttf": "font/ttf",
};

// Requests the app tried to make outside its own bundle. Always refused; kept so
// the end-to-end tests can assert that there were none.
const externalRequests: string[] = [];
(globalThis as Record<string, unknown>)["__szpExternalRequests"] = externalRequests;

protocol.registerSchemesAsPrivileged([
  {
    scheme: "app",
    privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true, codeCache: true },
  },
]);

async function serve(request: Request): Promise<Response> {
  const url = new URL(request.url);
  const relative = decodeURIComponent(url.pathname === "/" ? "/index.html" : url.pathname);
  const file = path.normalize(path.join(APP_ROOT, relative));
  if (!file.startsWith(APP_ROOT + path.sep)) return new Response("forbidden", { status: 403 });
  try {
    const data = await readFile(file);
    const type = MIME[path.extname(file).toLowerCase()] ?? "application/octet-stream";
    return new Response(new Uint8Array(data), { headers: { "content-type": type } });
  } catch {
    return new Response("not found", { status: 404 });
  }
}

function createWindow(): void {
  const window = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1100,
    minHeight: 640,
    show: false,
    title: "SZPMath",
    icon: path.join(__dirname, "../icons/icon.png"),
    backgroundColor: "#f5f5f7",
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  window.once("ready-to-show", () => window.show());
  window.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  window.webContents.on("will-navigate", (event, target) => {
    if (!target.startsWith(ORIGIN)) event.preventDefault();
  });
  void window.loadURL(`${ORIGIN}/index.html`);
}

// Export (SPEC §8.9). The page asks; the user always chooses where the file goes.
async function saveAs(window: BrowserWindow, name: string, data: Buffer, extension: "pdf" | "png"): Promise<boolean> {
  const safe = path.basename(String(name)).replace(/[<>:"/\\|?*]/g, "");
  const target = await dialog.showSaveDialog(window, {
    defaultPath: path.join(app.getPath("documents"), safe.endsWith(`.${extension}`) ? safe : `${safe}.${extension}`),
    filters: [{ name: extension.toUpperCase(), extensions: [extension] }],
  });
  if (target.canceled || !target.filePath) return false;
  await writeFile(target.filePath, data);
  return true;
}

ipcMain.handle("export:pdf", async (event, name: string) => {
  const window = BrowserWindow.fromWebContents(event.sender);
  if (!window) return false;
  const data = await event.sender.printToPDF({ printBackground: true, pageSize: "A4", margins: { top: 0.6, bottom: 0.6, left: 0.6, right: 0.6 } });
  return saveAs(window, name, data, "pdf");
});

ipcMain.handle("export:file", async (event, name: string, dataUrl: string) => {
  const window = BrowserWindow.fromWebContents(event.sender);
  const prefix = "data:image/png;base64,";
  if (!window || typeof dataUrl !== "string" || !dataUrl.startsWith(prefix)) return false;
  return saveAs(window, name, Buffer.from(dataUrl.slice(prefix.length), "base64"), "png");
});

void app.whenReady().then(() => {
  protocol.handle("app", serve);
  session.defaultSession.webRequest.onBeforeRequest((details, callback) => {
    if (/^(app|devtools|blob|data):/.test(details.url)) {
      callback({});
    } else {
      externalRequests.push(details.url);
      callback({ cancel: true });
    }
  });
  createWindow();
});

app.on("window-all-closed", () => app.quit());

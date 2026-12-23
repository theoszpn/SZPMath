// SZPMath desktop shell. Serves the web build over app:// (never file://), with
// context isolation, no node integration, and every external request refused.
import { app, BrowserWindow, dialog, ipcMain, net, protocol, session, shell } from "electron";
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

// The update check (SPEC §8.11): the one request this app may make. It reads the number of the
// latest published version, sends nothing about the user, and is made only when the page asks
// (at most once a day, and never when the setting is off). Both addresses are fixed here.
const UPDATE_FEED = "https://api.github.com/repos/theoszpn/SZPMath/releases/latest";
const RELEASES_PAGE = "https://github.com/theoszpn/SZPMath/releases/latest";
const updateRequests: string[] = [];
(globalThis as Record<string, unknown>)["__szpUpdateRequests"] = updateRequests;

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

ipcMain.handle("update:latest", async (): Promise<string | null> => {
  // One request per launch at most, whatever the page asks.
  if (updateRequests.length > 0) return null;
  updateRequests.push(UPDATE_FEED);
  try {
    const response = await net.fetch(UPDATE_FEED, { headers: { accept: "application/vnd.github+json" }, signal: AbortSignal.timeout(8000), redirect: "error", credentials: "omit" });
    if (!response.ok) return null;
    const tag: unknown = ((await response.json()) as { tag_name?: unknown }).tag_name;
    return typeof tag === "string" && /^v?\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$/.test(tag) ? tag.replace(/^v/, "") : null;
  } catch {
    // Offline, refused or unreadable: silent.
    return null;
  }
});

ipcMain.handle("update:open", async () => {
  await shell.openExternal(RELEASES_PAGE);
});

// The same id as `build.appId` in package.json, which the installer writes on its shortcuts:
// Windows then groups the window under the SZPMath icon in the taskbar, not under Electron's.
if (process.platform === "win32") app.setAppUserModelId("fr.szpmath.app");

void app.whenReady().then(() => {
  protocol.handle("app", serve);
  session.defaultSession.webRequest.onBeforeRequest((details, callback) => {
    if (/^(app|devtools|blob|data):/.test(details.url) || (details.url === UPDATE_FEED && details.webContentsId === undefined)) {
      callback({});
    } else {
      externalRequests.push(details.url);
      callback({ cancel: true });
    }
  });
  createWindow();
});

app.on("window-all-closed", () => app.quit());

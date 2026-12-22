// The only bridge between the page and the desktop shell. Kept minimal on purpose.
import { contextBridge, ipcRenderer } from "electron";

contextBridge.exposeInMainWorld("szpmathDesktop", {
  platform: process.platform,
  /** Saves the current page, as printed, to a PDF the user chooses. */
  savePdf: (name: string): Promise<boolean> => ipcRenderer.invoke("export:pdf", name),
  /** Saves an image produced by the page to a file the user chooses. */
  saveFile: (name: string, dataUrl: string): Promise<boolean> => ipcRenderer.invoke("export:file", name, dataUrl),
  /** The number of the latest published version, or null (offline, or already asked). SPEC §8.11. */
  latestVersion: (): Promise<string | null> => ipcRenderer.invoke("update:latest"),
  /** Opens the download page in the system browser. */
  openReleases: (): Promise<void> => ipcRenderer.invoke("update:open"),
});

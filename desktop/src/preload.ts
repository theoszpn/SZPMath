// The only bridge between the page and the desktop shell. Kept minimal on purpose.
import { contextBridge, ipcRenderer } from "electron";

contextBridge.exposeInMainWorld("szpmathDesktop", {
  platform: process.platform,
  /** Saves the current page, as printed, to a PDF the user chooses. */
  savePdf: (name: string): Promise<boolean> => ipcRenderer.invoke("export:pdf", name),
  /** Saves an image produced by the page to a file the user chooses. */
  saveFile: (name: string, dataUrl: string): Promise<boolean> => ipcRenderer.invoke("export:file", name, dataUrl),
});

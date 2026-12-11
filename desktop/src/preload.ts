// The only bridge between the page and the desktop shell. Kept minimal on purpose.
import { contextBridge } from "electron";

contextBridge.exposeInMainWorld("szpmathDesktop", { platform: process.platform });

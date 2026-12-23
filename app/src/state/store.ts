// Local state that survives restarts: settings, favourites, recents, layout.
// Small and synchronous, so it lives in localStorage; history and practice results
// (larger, added at milestone 3) go to IndexedDB through platform/storage.
import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { InspectorRect } from "../components/Inspector";

export type Theme = "light" | "dark" | "system";
export type SystemDisplay = "matrix" | "brace";

interface State {
  theme: Theme;
  systemDisplay: SystemDisplay;
  rounding: { general: number; probability: number };
  /** Background grid behind charts. */
  chartGrid: boolean;
  /** A drawing stays at the top of the explanation while it is scrolled. */
  pinGraph: boolean;
  sidebarOpen: boolean;
  /** The welcome of the first launch was finished or skipped (SPEC §8.12): it is not shown again. */
  welcomeSeen: boolean;
  /** The desktop app may ask once a day whether a newer version exists (SPEC §8.11). */
  updateCheck: boolean;
  updateCheckedAt: number;
  /** The latest version the last check read, and the one the user chose not to be told about again. */
  updateLatest: string | null;
  updateDismissed: string | null;
  favourites: string[];
  recents: string[];
  lastPage: Record<string, string>;
  inputWidth: Record<string, number>;
  inspector: InspectorRect;
  /** What each page remembers between visits (its input). */
  pages: Record<string, unknown>;
  /** Typed clipboard shared by the pages: a matrix copied here can be pasted there. */
  clipboard: { type: "matrix" | "vector" | "table" | "expression"; value: unknown } | null;
  setPage: (pageId: string, state: unknown) => void;
  set: (patch: Partial<State>) => void;
  toggleSidebar: () => void;
  toggleFavourite: (path: string) => void;
  visit: (module: string, page: string, path: string) => void;
  reset: () => void;
}

const DEFAULTS = {
  theme: "light" as Theme,
  systemDisplay: "matrix" as SystemDisplay,
  rounding: { general: 2, probability: 4 },
  chartGrid: true,
  pinGraph: true,
  sidebarOpen: true,
  welcomeSeen: false,
  updateCheck: true,
  updateCheckedAt: 0,
  updateLatest: null as string | null,
  updateDismissed: null as string | null,
  favourites: [] as string[],
  recents: [] as string[],
  lastPage: {} as Record<string, string>,
  inputWidth: {} as Record<string, number>,
  inspector: { x: 100000, y: 16, width: 360, height: 420 } as InspectorRect,
  pages: {} as Record<string, unknown>,
  clipboard: null as State["clipboard"],
};

export const useStore = create<State>()(
  persist(
    (set) => ({
      ...DEFAULTS,
      set: (patch) => set(patch),
      setPage: (pageId, state) => set((s) => ({ pages: { ...s.pages, [pageId]: state } })),
      toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
      toggleFavourite: (path) => set((s) => ({ favourites: s.favourites.includes(path) ? s.favourites.filter((p) => p !== path) : [...s.favourites, path] })),
      visit: (module, page, path) => set((s) => ({ lastPage: { ...s.lastPage, [module]: page }, recents: [path, ...s.recents.filter((p) => p !== path)].slice(0, 6) })),
      reset: () => set({ ...DEFAULTS }),
    }),
    {
      name: "szpmath",
      version: 1,
      partialize: ({ clipboard: _clipboard, ...rest }) => rest,
      // What is stored is laid over the defaults; a stored state without `welcomeSeen`, or with
      // anything but `true` there, is one that has not seen the welcome.
      merge: (stored, current) => {
        const state = typeof stored === "object" && stored !== null ? (stored as Partial<State>) : {};
        return { ...current, ...state, welcomeSeen: state.welcomeSeen === true };
      },
    },
  ),
);

/** The theme actually applied, with "system" resolved. */
export function resolveTheme(theme: Theme): "light" | "dark" {
  if (theme !== "system") return theme;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

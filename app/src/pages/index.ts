// The built pages, found from the folders: `pages/<module>/<page>/index.tsx`. A page exists
// for the shell as soon as its folder does; until then the shell shows the under-construction
// state (SPEC §7). Each page is loaded on first visit.
import { lazy, type ComponentType, type LazyExoticComponent } from "react";
import type { PageEntry } from "../curriculum/registry";

type PageModule = { default: ComponentType<{ page: PageEntry }> };

const found = import.meta.glob<PageModule>("./*/*/index.tsx");

/** Keyed by "module/page". */
export const PAGE_COMPONENTS: Record<string, LazyExoticComponent<PageModule["default"]>> = Object.fromEntries(
  Object.entries(found).map(([path, load]) => [path.slice("./".length, -"/index.tsx".length), lazy(load)]),
);

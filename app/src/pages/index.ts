// The built pages. A page appears here once it exists; until then the shell shows
// the under-construction state (SPEC §7).
import { lazy, type ComponentType, type LazyExoticComponent } from "react";
import type { PageEntry } from "../curriculum/registry";

type PageComponent = LazyExoticComponent<ComponentType<{ page: PageEntry }>>;

export const PAGE_COMPONENTS: Record<string, PageComponent> = {
  "algebre/pivot-gauss": lazy(() => import("./algebre/pivot-gauss")),
};

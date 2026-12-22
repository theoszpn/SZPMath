/// <reference types="vite/client" />
declare const __APP_VERSION__: string;

declare module "virtual:concept-pages" {
  /** For each glossary concept, the pages ("module/page") that use it. Built by vite.config.ts. */
  const pages: Record<string, string[]>;
  export default pages;
}

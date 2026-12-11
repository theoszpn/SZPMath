// Renders the SZPMath mark (logo option C2) to desktop/icons: the master SVG and a
// 1024 px PNG, from which electron-builder derives the .ico and .icns files.
import { chromium } from "@playwright/test";
import { mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const out = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../desktop/icons");
mkdirSync(out, { recursive: true });
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 120 120">
  <defs><linearGradient id="bg" x1="0" y1="0" x2="0.6" y2="1"><stop offset="0" stop-color="#38bdf8"/><stop offset="1" stop-color="#1d4ed8"/></linearGradient></defs>
  <rect width="120" height="120" rx="27" fill="url(#bg)"/>
  <polygon points="30,27 76,27 76,40 48,40 66,60 48,80 76,80 76,93 30,93 30,86 52,60 30,34" fill="#ffffff"/>
  <rect x="86" y="27" width="6" height="66" rx="3" fill="#e0f2fe"/>
</svg>`;
writeFileSync(path.join(out, "icon.svg"), svg);
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1024, height: 1024 } });
await page.setContent(`<body style="margin:0;background:transparent">${svg}</body>`);
await page.screenshot({ path: path.join(out, "icon.png"), omitBackground: true });
await browser.close();
console.log("icon written to", out);

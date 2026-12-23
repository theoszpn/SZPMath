// Lays pictures side by side in one image (contact sheets, before/after pairs).
// Usage: node docs/audit/2026-12-23/tools/sheet.mjs <out.png> <columns> <cell width px> [--crop=<height px>] <file[=caption]> ...
import { chromium } from "@playwright/test";
import { readFileSync } from "node:fs";
import path from "node:path";

const args = process.argv.slice(2);
const crop = Number((args.find((a) => a.startsWith("--crop=")) ?? "--crop=0").split("=")[1]);
const [out, columns, width, ...files] = args.filter((a) => !a.startsWith("--"));
const cells = files.map((spec) => {
  const [file, caption] = spec.split("=");
  const data = readFileSync(file).toString("base64");
  return `<figure><figcaption>${caption ?? path.basename(file, ".png")}</figcaption><div class="frame"><img src="data:image/png;base64,${data}"></div></figure>`;
});
const html = `<style>
  body { margin: 0; padding: 0; background: #ffffff; font: 600 15px system-ui, sans-serif; color: #111; width: max-content; }
  .grid { padding: 12px; background: #ffffff; width: max-content; display: grid; grid-template-columns: repeat(${columns}, ${width}px); gap: 12px; }
  figure { margin: 0; } figcaption { padding: 2px 0 6px; }
  .frame { border: 1px solid #999; overflow: hidden; ${crop ? `max-height: ${crop}px;` : ""} }
  img { width: 100%; display: block; }
</style><div class="grid">${cells.join("")}</div>`;
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
await page.setContent(html);
await page.locator(".grid").screenshot({ path: out });
await browser.close();

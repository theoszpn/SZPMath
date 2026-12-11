// Export of an explanation to PNG or PDF (SPEC §8.9): the whole derivation, not the viewport.
// The desktop shell saves through its own dialogs; the web build uses the browser.
import { toPng } from "html-to-image";

interface DesktopBridge {
  platform: string;
  savePdf(name: string): Promise<boolean>;
  saveFile(name: string, dataUrl: string): Promise<boolean>;
}

const desktop = (): DesktopBridge | undefined => (window as unknown as { szpmathDesktop?: DesktopBridge }).szpmathDesktop;

// A printed page is always in the light theme, whatever the app shows.
let themeBeforePrint: string | null | undefined;
function lightForPrint(): void {
  if (themeBeforePrint !== undefined) return;
  themeBeforePrint = document.documentElement.getAttribute("data-theme");
  document.documentElement.setAttribute("data-theme", "light");
}
function restoreAfterPrint(): void {
  if (themeBeforePrint === undefined) return;
  if (themeBeforePrint === null) document.documentElement.removeAttribute("data-theme");
  else document.documentElement.setAttribute("data-theme", themeBeforePrint);
  themeBeforePrint = undefined;
}
window.addEventListener("beforeprint", lightForPrint);
window.addEventListener("afterprint", restoreAfterPrint);

const nextFrame = () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));

export async function exportPng(element: HTMLElement, name: string): Promise<void> {
  // Captured as it would print: light theme, with the title that only printing shows.
  lightForPrint();
  document.documentElement.setAttribute("data-exporting", "");
  let dataUrl: string;
  try {
    await nextFrame();
    const style = getComputedStyle(document.documentElement);
    const margin = parseFloat(style.getPropertyValue("--space-6")) || 0;
    dataUrl = await toPng(element, {
      backgroundColor: style.getPropertyValue("--color-surface").trim(),
      pixelRatio: 2,
      style: { padding: `${margin}px` },
      width: element.scrollWidth + 2 * margin,
      height: element.scrollHeight + 2 * margin,
    });
  } finally {
    document.documentElement.removeAttribute("data-exporting");
    restoreAfterPrint();
  }
  const bridge = desktop();
  if (bridge?.saveFile) {
    await bridge.saveFile(`${name}.png`, dataUrl);
    return;
  }
  const link = document.createElement("a");
  link.href = dataUrl;
  link.download = `${name}.png`;
  link.click();
}

/** Prints the page with the print stylesheet, which keeps only the explanation. */
export async function exportPdf(name: string): Promise<void> {
  const bridge = desktop();
  lightForPrint();
  try {
    if (bridge?.savePdf) await bridge.savePdf(`${name}.pdf`);
    else window.print();
  } finally {
    restoreAfterPrint();
  }
}

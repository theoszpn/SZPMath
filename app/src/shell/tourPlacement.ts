// Where the bubble of the guided tour goes (SPEC §8.12): beside what it describes, never on it,
// never out of the window. Pure geometry, so that it is tested without a browser.

export interface Box {
  left: number;
  top: number;
  width: number;
  height: number;
}

const overlap = (a: Box, b: Box): number => {
  const width = Math.min(a.left + a.width, b.left + b.width) - Math.max(a.left, b.left);
  const height = Math.min(a.top + a.height, b.top + b.height) - Math.max(a.top, b.top);
  return width > 0 && height > 0 ? width * height : 0;
};

/**
 * The top-left corner of a bubble of the given size. It is tried below, above, right and left of
 * the target, at three alignments each; a place that leaves the window or touches the target is
 * refused, and among the others the one covering the least of `avoid` (what the step also shows)
 * wins. Without a target, or when the target leaves no room on any side, the bubble takes the
 * corner of the window that hides the least.
 */
export function placeBubble(target: Box | null, avoid: Box[], size: { width: number; height: number }, view: { width: number; height: number }, gap: number, margin: number): { left: number; top: number } {
  const maxLeft = Math.max(margin, view.width - size.width - margin);
  const maxTop = Math.max(margin, view.height - size.height - margin);
  const clampLeft = (left: number) => Math.min(Math.max(left, margin), maxLeft);
  const clampTop = (top: number) => Math.min(Math.max(top, margin), maxTop);
  if (!target) return { left: clampLeft((view.width - size.width) / 2), top: clampTop((view.height - size.height) / 2) };

  const right = target.left + target.width;
  const bottom = target.top + target.height;
  const across = [target.left, target.left + (target.width - size.width) / 2, right - size.width].map(clampLeft);
  const along = [target.top, target.top + (target.height - size.height) / 2, bottom - size.height].map(clampTop);
  const candidates = [
    ...across.map((left) => ({ left, top: bottom + gap })),
    ...across.map((left) => ({ left, top: target.top - gap - size.height })),
    ...along.map((top) => ({ left: right + gap, top })),
    ...along.map((top) => ({ left: target.left - gap - size.width, top })),
  ];
  const corners = [
    { left: maxLeft, top: maxTop },
    { left: margin, top: maxTop },
    { left: maxLeft, top: margin },
    { left: margin, top: margin },
  ];
  const cost = (place: { left: number; top: number }) => avoid.reduce((sum, box) => sum + overlap({ ...place, ...size }, box), 0);
  const inside = (place: { left: number; top: number }) => place.left >= margin && place.top >= margin && place.left <= maxLeft && place.top <= maxTop;
  let best: { left: number; top: number } | null = null;
  let bestCost = Infinity;
  for (const place of candidates) {
    if (!inside(place) || overlap({ ...place, ...size }, target) > 0) continue;
    const c = cost(place);
    if (c < bestCost) [best, bestCost] = [place, c];
  }
  if (best) return best;
  // No side has room: the corner hiding the least of the target, then of the rest.
  for (const place of corners) {
    const c = overlap({ ...place, ...size }, target) * 1000 + cost(place);
    if (c < bestCost) [best, bestCost] = [place, c];
  }
  return best ?? corners[0]!;
}

/** The path of a window-sized shape with a rectangular hole for each box (even-odd rule). */
export function holesPath(view: { width: number; height: number }, holes: Box[]): string {
  const rect = (b: Box) => `M${b.left} ${b.top}h${b.width}v${b.height}h${-b.width}Z`;
  return rect({ left: 0, top: 0, ...view }) + holes.map(rect).join("");
}

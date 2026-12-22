// Where the names go on a drawing of the plane: pure geometry, no drawing. Each name tries its
// candidate positions in order of preference and keeps the first one that touches nothing
// already placed; when none is free, the one that overlaps least.

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** Height and mean character width of a name, in the units of the drawing. */
export const LABEL_HEIGHT = 14;
const CHARACTER = 7;
const SMALL = 0.7;
const PADDING = 2;

/** The room a name takes: an index (`D_1`) counts for a smaller letter. */
export function labelSize(text: string): { w: number; h: number } {
  const [base = "", index = ""] = text.split("_");
  return { w: Math.ceil(base.length * CHARACTER + index.length * CHARACTER * SMALL) + 2 * PADDING, h: LABEL_HEIGHT };
}

export function overlapArea(a: Box, b: Box): number {
  const w = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
  const h = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
  return w > 0 && h > 0 ? w * h : 0;
}

/** The part of `box` that sticks out of `bounds`. */
export function outsideArea(box: Box, bounds: Box): number {
  return box.w * box.h - overlapArea(box, bounds);
}

/** The index of the best candidate: the first with no collision, else the least cost. */
export function choose(candidates: Box[], taken: Box[], bounds: Box): number {
  let best = 0;
  let least = Number.POSITIVE_INFINITY;
  for (const [i, box] of candidates.entries()) {
    const cost = outsideArea(box, bounds) * 4 + taken.reduce((sum, other) => sum + overlapArea(box, other), 0);
    if (cost === 0) return i;
    if (cost < least) {
      least = cost;
      best = i;
    }
  }
  return best;
}

export interface Placed {
  box: Box;
  /** `start` when the text begins at `box.x`, `end` when it ends at `box.x + box.w`. */
  anchor: "start" | "end";
  /** Baseline of the text. */
  baseline: number;
  index: number;
}

/** The eight places around a point, nearest first, for a name of the given size. */
export function around(x: number, y: number, size: { w: number; h: number }, gap = 7): { box: Box; anchor: "start" | "end" }[] {
  const { w, h } = size;
  const east = { x: x + gap, w };
  const west = { x: x - gap - w, w };
  const north = y - gap - h;
  const south = y + gap;
  const middle = y - h / 2;
  return [
    { box: { ...east, y: north, h }, anchor: "start" },
    { box: { ...west, y: north, h }, anchor: "end" },
    { box: { ...east, y: south, h }, anchor: "start" },
    { box: { ...west, y: south, h }, anchor: "end" },
    { box: { x: x - w / 2, w, y: north - 2, h }, anchor: "start" },
    { box: { x: x - w / 2, w, y: south + 2, h }, anchor: "start" },
    { box: { ...east, y: middle, h }, anchor: "start" },
    { box: { ...west, y: middle, h }, anchor: "end" },
  ];
}

/** Places a name next to a point. */
export function placeAround(x: number, y: number, text: string, taken: Box[], bounds: Box): Placed {
  const options = around(x, y, labelSize(text));
  const index = choose(options.map((o) => o.box), taken, bounds);
  const { box, anchor } = options[index]!;
  return { box, anchor, baseline: box.y + box.h - 3, index };
}

/** Places the name of a segment `from` → `to`, on either side of it, at several distances along it. */
export function placeAlong(from: [number, number], to: [number, number], text: string, taken: Box[], bounds: Box): Placed {
  const size = labelSize(text);
  const { w, h } = size;
  const options: { box: Box; anchor: "start" }[] = [];
  const dx = to[0] - from[0];
  const dy = to[1] - from[1];
  const length = Math.hypot(dx, dy) || 1;
  // The normal pointing up on the screen first, then the other side.
  const normal: [number, number] = dy / length <= 0 || dx === 0 ? [dy / length, -dx / length] : [-dy / length, dx / length];
  const up: [number, number] = normal[1] <= 0 ? normal : [-normal[0], -normal[1]];
  for (const side of [1, -1]) {
    for (const t of [0.08, 0.2, 0.33, 0.46, 0.6, 0.72, 0.84, 0.93]) {
      const px = from[0] + t * dx + side * up[0] * (h / 2 + 4);
      const py = from[1] + t * dy + side * up[1] * (h / 2 + 4);
      options.push({ box: { x: px - w / 2, y: py - h / 2, w, h }, anchor: "start" });
    }
  }
  const index = choose(options.map((o) => o.box), taken, bounds);
  const { box, anchor } = options[index]!;
  return { box, anchor, baseline: box.y + box.h - 3, index };
}

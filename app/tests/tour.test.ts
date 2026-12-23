import { describe, expect, it } from "vitest";
import { holesPath, placeBubble, type Box } from "../src/shell/tourPlacement";

const VIEW = { width: 1280, height: 680 };
const SIZE = { width: 340, height: 180 };
const GAP = 12;
const MARGIN = 8;
const place = (target: Box | null, avoid: Box[] = []) => ({ ...placeBubble(target, avoid, SIZE, VIEW, GAP, MARGIN), ...SIZE });
const touches = (a: Box, b: Box) => a.left < b.left + b.width && b.left < a.left + a.width && a.top < b.top + b.height && b.top < a.top + a.height;
const inView = (box: Box) => box.left >= MARGIN && box.top >= MARGIN && box.left + box.width <= VIEW.width - MARGIN && box.top + box.height <= VIEW.height - MARGIN;

describe("the bubble of the guided tour", () => {
  it("is centred when there is nothing to point at", () => {
    expect(place(null)).toMatchObject({ left: 470, top: 250 });
  });

  it("goes below a target at the top and above one at the bottom", () => {
    const top = { left: 600, top: 20, width: 80, height: 30 };
    expect(place(top).top).toBe(62);
    const bottom = { left: 600, top: 640, width: 80, height: 30 };
    expect(place(bottom).top).toBe(640 - GAP - SIZE.height);
  });

  it("never covers the target and never leaves the window, wherever the target is", () => {
    for (let left = 0; left <= 1200; left += 100) {
      for (let top = 0; top <= 640; top += 40) {
        const target = { left, top, width: 80, height: 40 };
        const bubble = place(target);
        expect(touches(bubble, target), `${left},${top}`).toBe(false);
        expect(inView(bubble), `${left},${top}`).toBe(true);
      }
    }
  });

  it("stays off what the step also shows when another side is free", () => {
    const target = { left: 500, top: 300, width: 60, height: 24 };
    const inspector = { left: 400, top: 336, width: 360, height: 320 };
    expect(touches(place(target, [inspector]), inspector)).toBe(false);
  });

  it("takes a corner, inside the window, when the target fills it", () => {
    const bubble = place({ left: 0, top: 0, width: 1280, height: 680 });
    expect(inView(bubble)).toBe(true);
  });
});

describe("the shape of the dimmed layer", () => {
  it("has one hole per highlighted box", () => {
    expect(holesPath({ width: 10, height: 8 }, [{ left: 1, top: 2, width: 3, height: 4 }])).toBe("M0 0h10v8h-10ZM1 2h3v4h-3Z");
  });
});

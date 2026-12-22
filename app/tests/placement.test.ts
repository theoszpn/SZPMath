// The placement of names on the drawing of the plane: they avoid each other, the points and the edge.
import { describe, expect, it } from "vitest";
import { choose, labelSize, overlapArea, placeAlong, placeAround, type Box } from "../src/components/charts/placement";

const bounds: Box = { x: 18, y: 18, w: 524, h: 364 };

describe("placement of names", () => {
  it("measures an overlap", () => {
    expect(overlapArea({ x: 0, y: 0, w: 10, h: 10 }, { x: 5, y: 5, w: 10, h: 10 })).toBe(25);
    expect(overlapArea({ x: 0, y: 0, w: 10, h: 10 }, { x: 20, y: 0, w: 5, h: 5 })).toBe(0);
  });
  it("gives an index less room than a letter and a half", () => {
    expect(labelSize("D_1").w).toBeLessThan(labelSize("DD").w + 6);
    expect(labelSize("M").w).toBeLessThan(labelSize("M_1").w);
  });
  it("keeps the preferred place when it is free", () => {
    const placed = placeAround(200, 200, "M", [], bounds);
    expect(placed.index).toBe(0);
    expect(placed.anchor).toBe("start");
  });
  it("moves a name away from a point that is in its way", () => {
    const blocker: Box = { x: 205, y: 180, w: 14, h: 14 };
    const placed = placeAround(200, 200, "M", [blocker], bounds);
    expect(placed.index).toBeGreaterThan(0);
    expect(overlapArea(placed.box, blocker)).toBe(0);
  });
  it("moves a name back inside the drawing near an edge", () => {
    const placed = placeAround(535, 200, "M_1", [], bounds);
    expect(placed.box.x + placed.box.w).toBeLessThanOrEqual(bounds.x + bounds.w);
    const top = placeAround(300, 20, "M", [], bounds);
    expect(top.box.y).toBeGreaterThanOrEqual(bounds.y);
  });
  it("places two names near the same point without overlap", () => {
    const first = placeAround(200, 200, "A", [], bounds);
    const second = placeAround(204, 202, "B", [first.box], bounds);
    expect(overlapArea(first.box, second.box)).toBe(0);
  });
  it("slides the name of a line along it to leave a taken place", () => {
    const from: [number, number] = [20, 300];
    const to: [number, number] = [520, 100];
    const alone = placeAlong(from, to, "d_1", [], bounds);
    const crowded = placeAlong(from, to, "d_1", [alone.box], bounds);
    expect(crowded.index).not.toBe(alone.index);
    expect(overlapArea(alone.box, crowded.box)).toBe(0);
  });
  it("falls back on the least bad place when everything is taken", () => {
    const wall: Box = { x: 0, y: 0, w: 600, h: 400 };
    const small: Box = { x: 100, y: 100, w: 4, h: 4 };
    expect(choose([wall, small], [wall], bounds)).toBe(1);
  });
});

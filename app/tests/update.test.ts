// Unit tests of the update notice: version order, the once-a-day rule and what is announced.
import { describe, expect, it } from "vitest";
import { checkDue, isNewer, parseVersion, versionToAnnounce } from "../src/platform/update";

describe("update notice", () => {
  it("reads version numbers with or without the leading v", () => {
    expect(parseVersion("v2.1.0")).toEqual({ numbers: [2, 1, 0], pre: [] });
    expect(parseVersion("2.0.0-beta.2")).toEqual({ numbers: [2, 0, 0], pre: ["beta", "2"] });
    expect(parseVersion("latest")).toBeNull();
  });
  it("orders versions as semantic versioning does", () => {
    expect(isNewer("2.0.1", "2.0.0")).toBe(true);
    expect(isNewer("2.10.0", "2.9.9")).toBe(true);
    expect(isNewer("2.0.0", "2.0.0")).toBe(false);
    expect(isNewer("1.9.9", "2.0.0")).toBe(false);
    expect(isNewer("2.0.0", "2.0.0-beta.2")).toBe(true);
    expect(isNewer("2.0.0-beta.2", "2.0.0")).toBe(false);
    expect(isNewer("2.0.0-beta.10", "2.0.0-beta.2")).toBe(true);
    expect(isNewer("2.0.0-rc.1", "2.0.0-beta.2")).toBe(true);
    expect(isNewer("nonsense", "2.0.0")).toBe(false);
  });
  it("checks at most once a day, and never when turned off", () => {
    const day = 24 * 60 * 60 * 1000;
    expect(checkDue(true, 0, day)).toBe(true);
    expect(checkDue(true, 1000, 1000 + day - 1)).toBe(false);
    expect(checkDue(false, 0, 10 * day)).toBe(false);
  });
  it("announces only a later version that was not dismissed", () => {
    expect(versionToAnnounce("v2.1.0", "2.0.0", null, true)).toBe("2.1.0");
    expect(versionToAnnounce("2.1.0", "2.0.0", "2.1.0", true)).toBeNull();
    expect(versionToAnnounce("2.1.0", "2.0.0", null, false)).toBeNull();
    expect(versionToAnnounce("2.0.0", "2.0.0", null, true)).toBeNull();
    expect(versionToAnnounce(null, "2.0.0", null, true)).toBeNull();
  });
});

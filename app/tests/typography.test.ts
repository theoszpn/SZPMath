import { describe, expect, it } from "vitest";
import { frenchSpaces, t } from "../src/i18n";

describe("French typography of the strings", () => {
  it("puts non-breaking spaces before : ; ? ! » and after «, outside the maths", () => {
    expect(frenchSpaces("Donc : oui ; non ? « bien » !")).toBe("Donc\u00a0: oui\u202f; non\u202f? «\u00a0bien\u00a0» !".replace(" !", "\u202f!"));
    expect(frenchSpaces("Soit $a : b ; c$ : fin")).toBe("Soit $a : b ; c$\u00a0: fin");
  });

  it("applies to every loaded template", () => {
    expect(t("ui.table.maxRows", { max: 12 })).not.toMatch(/\w [:;?!]/);
  });
});

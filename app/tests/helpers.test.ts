// Unit tests of the pure helpers of the UI: strings, number formatting, clipboard text,
// the row-operation preview and the practice summary.
import { describe, expect, it } from "vitest";
import { rowOperationToLatex } from "../src/components/math/ExpressionField";
import { gridToText, looksLikeEntry, parseGrid } from "../src/components/math/MatrixInput";
import { plainMath, valuesIn } from "../src/components/math/tex";
import { agree, hasKey, t, template } from "../src/i18n";
import { formatNumber } from "../src/i18n/format";
import { summarise } from "../src/state/records";

describe("strings", () => {
  it("resolves a key and fills its placeholders", () => {
    expect(t("ui.matrix.cell", { row: 2, col: 3 })).toBe("Ligne 2, colonne 3");
  });
  it("agrees each word with its own count", () => {
    const counts: Record<string, string> = { k: "1", n: "5", lam: "1{,}5", zero: "0" };
    const source = "{{k}} {{k|objet|objets}}, {{n|objet|objets}}, {{lam|appel|appels}}, {{zero|cas|cas nuls}}";
    expect(agree(source, (name) => counts[name])).toBe("{{k}} objet, objets, appel, cas");
  });

  it("uses the singular form below two", () => {
    expect(t("practice.done.score", { count: 1, total: 4 })).toContain("1 réponse juste");
    expect(t("practice.done.score", { count: 3, total: 4 })).toContain("3 réponses justes");
  });
  it("makes a missing key visible instead of failing", () => {
    expect(hasKey("no.such.key")).toBe(false);
    expect(t("no.such.key")).toBe("⟦no.such.key⟧");
  });
  it("keeps placeholders and concept links in a raw template", () => {
    expect(template("gauss.pivot.last")).toMatch(/\{\{p\}\}.*\[\[pivot\|pivot\]\]/);
  });
});

describe("numbers outside mathematical notation", () => {
  it("uses the French decimal comma and rounds", () => {
    expect(formatNumber(3.14159)).toBe("3,14");
    expect(formatNumber(0.5, 0)).toMatch(/^[01]$/);
  });
});

describe("clipboard text of a matrix", () => {
  it("round-trips through tab-separated text, as spreadsheets write it", () => {
    const rows = [["1", "-2", "1/3"], ["0", "4", "x"]];
    expect(parseGrid(gridToText(rows))).toEqual(rows);
    expect(parseGrid("1\t2\r\n3\t4\r\n")).toEqual([["1", "2"], ["3", "4"]]);
  });
  it("tells entries from text that cannot be one", () => {
    for (const ok of ["", "3", "-1/2", "2,5", "2a+1", "2 x", "3 sqrt(2)", "√2", "√(x)"]) expect(looksLikeEntry(ok)).toBe(true);
    for (const bad of ["é", "3 = 2", "a;b", "1 2", "2 3 4"]) expect(looksLikeEntry(bad)).toBe(false);
  });
});

describe("row operations as typed", () => {
  it("reads the usual writings", () => {
    expect(rowOperationToLatex("L1 <-> L3")).toBe("L_{1} \\leftrightarrow L_{3}");
    expect(rowOperationToLatex("L2 <- L2 - 2L1")).toBe("L_{2} \\leftarrow L_{2} - 2L_{1}");
    expect(rowOperationToLatex("L3 ← 5L3 − 12L2")).toBe("L_{3} \\leftarrow 5L_{3} - 12L_{2}");
    expect(rowOperationToLatex("L3 <- L3 - 12/5 L2")).toBe("L_{3} \\leftarrow L_{3} - \\tfrac{12}{5}L_{2}");
  });
  it("refuses what is not a row operation", () => {
    expect(rowOperationToLatex("L2 <- 3")).toBeNull();
    expect(rowOperationToLatex("x + 1")).toBeNull();
  });
});

describe("practice summary", () => {
  it("counts valid alternatives as successes", () => {
    const attempt = (verdict: "correct" | "valid-alternative" | "incorrect") => ({ page: "algebre/pivot-gauss", kind: "gauss.echelon", concepts: [], verdict, helped: false, at: 0 });
    expect(summarise([attempt("correct"), attempt("valid-alternative"), attempt("incorrect"), attempt("incorrect")])).toMatchObject({ answered: 4, success: 0.5 });
    expect(summarise([])).toMatchObject({ answered: 0, success: 0 });
  });
});

describe("matrix rows holding fractions", () => {
  it("get more room, and only they", async () => {
    const { roomyRows } = await import("../src/components/math/tex");
    expect(roomyRows("\\begin{pmatrix} \\frac{1}{2} \\\\ 1 \\end{pmatrix}")).toBe("\\begin{pmatrix} \\frac{1}{2} \\\\[0.5em] 1 \\end{pmatrix}");
    expect(roomyRows("\\begin{pmatrix} 1 \\\\ 2 \\end{pmatrix} + \\frac{1}{2}")).toBe("\\begin{pmatrix} 1 \\\\ 2 \\end{pmatrix} + \\frac{1}{2}");
  });
});

describe("a value as text, for the name of its button", () => {
  it("writes the usual notation on one line", () => {
    expect(plainMath("23")).toBe("23");
    expect(plainMath("-\\frac{2}{3}")).toBe("-2/3");
    expect(plainMath("\\dfrac{x + 1}{2}")).toBe("(x + 1)/2");
    expect(plainMath("3 \\sqrt{2}")).toBe("3 √2");
    expect(plainMath("0{,}25")).toBe("0,25");
    expect(plainMath("x_{1}^{2}")).toBe("x_1^2");
    expect(plainMath("\\left(\\frac{1}{2}\\right) \\pi")).toBe("(1/2) π");
  });
});

describe("values of a formula", () => {
  it("lists them in reading order with what they hold", () => {
    const latex = "x = \\htmlData{v=a}{\\frac{1}{2}} + \\htmlData{v=b}{\\sqrt{2}} + \\htmlData{v=a}{\\{3\\}}";
    expect(valuesIn(latex)).toEqual([
      { id: "a", latex: "\\frac{1}{2}" },
      { id: "b", latex: "\\sqrt{2}" },
      { id: "a", latex: "\\{3\\}" },
    ]);
  });
});

describe("a matrix in one line of text", () => {
  it("is read row by row", () => {
    expect(plainMath("\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}")).toBe("1 2 ; 3 4");
  });
});

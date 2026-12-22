"""How a determinant is computed and explained (SPEC §11.2).

- order 2: the diagonal rule;
- a line of zeros: the determinant is 0;
- triangular: the product of the diagonal;
- when one operation `L_i <- L_i + βL_j` (or on columns) leaves a line with a single non-zero
  coefficient, do it first: it does not change the determinant;
- otherwise expand along the line with the most zeros (ties: first column, then first row),
  the sign written `(-1)^{i+j}`. Every minor is a child step, never a bare number.

`plan` holds the decisions as data (used by `explain` and by the pages' `check`);
`explain` writes the explanation into a step and returns the id of the determinant's value.
"""

from __future__ import annotations

from sympy import Expr, Integer, Mul, expand

from ..printing import to_latex
from ..trace.matrices import Grid, matrices, par
from ..trace.model import Step, math, paragraph, plain, tex, text, val

TIMES = r" \times "


def _wrapped(latex: str, wrap: bool) -> str:
    return rf"\left({latex}\right)" if wrap else latex


def line_label(axis: str, index: int) -> str:
    return rf"{'L' if axis == 'row' else 'C'}_{{{index + 1}}}"


def _line(rows: list[list[Expr]], axis: str, index: int) -> list[Expr]:
    return list(rows[index]) if axis == "row" else [row[index] for row in rows]


def zero_line(rows: list[list[Expr]]) -> tuple[str, int] | None:
    n = len(rows)
    for axis in ("row", "col"):
        for index in range(n):
            if all(c == 0 for c in _line(rows, axis, index)):
                return axis, index
    return None


def triangular(rows: list[list[Expr]]) -> str | None:
    """`diagonal`, `upper`, `lower`, or None."""
    n = len(rows)
    upper = all(rows[i][j] == 0 for i in range(n) for j in range(i))
    lower = all(rows[i][j] == 0 for i in range(n) for j in range(i + 1, n))
    return "diagonal" if upper and lower else "upper" if upper else "lower" if lower else None


def choose_line(rows: list[list[Expr]]) -> tuple[str, int, int]:
    """The line to expand along and its number of zeros: most zeros; ties go to the first column, then the first row."""
    n = len(rows)
    best = ("col", 0, -1)
    for axis in ("col", "row"):
        for index in range(n):
            zeros = sum(1 for c in _line(rows, axis, index) if c == 0)
            if zeros > best[2]:
                best = (axis, index, zeros)
    return best


def find_operation(rows: list[list[Expr]]) -> dict | None:
    """One operation `X_target <- X_target + factor·X_source` after which a line has a single
    non-zero coefficient, when the best line has several. Only integer factors: the point is to save work."""
    n = len(rows)
    if n < 3 or n - choose_line(rows)[2] < 2:
        return None
    found = []
    # A row operation empties a column; a column operation empties a row.
    for op_axis, line_axis in (("row", "col"), ("col", "row")):
        for index in range(n):
            line = _line(rows, line_axis, index)
            where = [k for k, c in enumerate(line) if c != 0]
            if len(where) != 2 or not all(line[k].is_Rational for k in where):
                continue
            for target, source in ((where[1], where[0]), (where[0], where[1])):
                factor = -line[target] / line[source]
                if factor.is_Integer:
                    found.append({"axis": op_axis, "target": target, "source": source, "factor": factor, "line": (line_axis, index)})
    if not found:
        return None
    # Smallest factor first, then row operations, then the first line.
    return min(found, key=lambda op: (abs(op["factor"]), op["axis"] != "row", op["line"][1], -op["target"]))


def operation_latex(op: dict) -> str:
    """`L_2 \\leftarrow L_2 - 3L_1`."""
    letter = "L" if op["axis"] == "row" else "C"
    factor = op["factor"]
    amount = "" if abs(factor) == 1 else to_latex(abs(factor))
    return rf"{letter}_{{{op['target'] + 1}}} \leftarrow {letter}_{{{op['target'] + 1}}} {'-' if factor < 0 else '+'} {amount}{letter}_{{{op['source'] + 1}}}"


def apply_operation(rows: list[list[Expr]], op: dict) -> list[list[Expr]]:
    out = [list(row) for row in rows]
    n = len(rows)
    for k in range(n):
        if op["axis"] == "row":
            out[op["target"]][k] = expand(rows[op["target"]][k] + op["factor"] * rows[op["source"]][k])
        else:
            out[k][op["target"]] = expand(rows[k][op["target"]] + op["factor"] * rows[k][op["source"]])
    return out


def plan(rows: list[list[Expr]]) -> dict:
    """The decision taken for this matrix, as data. `method`: order1 | order2 | zero | triangular | operation | expansion."""
    n = len(rows)
    if n == 1:
        return {"method": "order1"}
    if n == 2:
        return {"method": "order2"}
    empty = zero_line(rows)
    if empty:
        return {"method": "zero", "line": empty}
    shape = triangular(rows)
    if shape:
        return {"method": "triangular", "shape": shape}
    op = find_operation(rows)
    if op:
        return {"method": "operation", "operation": op, "line": op["line"]}
    axis, index, zeros = choose_line(rows)
    return {"method": "expansion", "line": (axis, index), "zeros": zeros}


def expansion_terms(rows: list[list[Expr]], axis: str, index: int) -> list[tuple[int, int]]:
    """Positions (i, j) of the non-zero coefficients of a line, in order."""
    n = len(rows)
    positions = [(index, k) if axis == "row" else (k, index) for k in range(n)]
    return [(i, j) for i, j in positions if rows[i][j] != 0]


def _merged(*highlights: dict | None) -> dict:
    out: dict = {}
    for highlight in highlights:
        for key, entries in (highlight or {}).items():
            out[key] = [*out.get(key, []), *entries]
    return out


def explain(step: Step, grid: Grid, name: str, *, depth: int = 0, fold_from: int = 1, lead: tuple = (), mark: dict | None = None) -> str:
    """Writes into `step` how the determinant of `grid` is computed; returns the id of its value.

    name       LaTeX of what is being computed (`\\det(A)`, `D_1`, `\\Delta_{2,1}`).
    fold_from  minors created at this depth or deeper are folded when shown (0 folds them all).
    lead       items shown before the first display (used for a minor: the matrix with a row and a column struck out).
    mark       a highlight added to the matrix as first displayed (e.g. the column Cramer's formulas replaced).
    """
    trace, rows, n = step.trace, grid.rows, grid.n
    head = [*lead, f"{name} ="]
    decision = plan(rows)
    method = decision["method"]
    step.concept("determinant")

    if method == "order1":
        value = step.value(rows[0][0], "determinant", derivation=rf"{name} = {to_latex(rows[0][0])}")
        step.add(matrices(*head, grid.item("bars", highlight=mark), rf"= {trace.ref(value)}"))
        return value

    if method == "order2":
        (a, b), (c, d) = rows
        total = expand(a * d - b * c)
        value = step.value(total, "determinant", derivation=rf"{par(a)} \times {par(d)} - {par(b)} \times {par(c)} = {to_latex(total)}")
        products = rf"{grid.ref(0, 0, True)} \times {grid.ref(1, 1, True)} - {grid.ref(0, 1, True)} \times {grid.ref(1, 0, True)}"
        step.add(matrices(*head, grid.item("bars", highlight=mark)))
        step.add(math(rf"{name} = {products} = {trace.ref(value)}", [value]))
        return value

    if method == "zero":
        axis, index = decision["line"]
        value = step.value(Integer(0), "determinant")
        key = "rows" if axis == "row" else "cols"
        step.add(matrices(*head, grid.item("bars", highlight=_merged({key: [{axis: index, "role": "target"}]}, mark))))
        step.add(paragraph(f"det.zero_line.{axis}", line=tex(line_label(axis, index)), name=tex(name), value=val(value)))
        return value

    if method == "triangular":
        diagonal = [rows[i][i] for i in range(n)]
        total = expand(Mul(*diagonal))
        value = step.value(total, "determinant", derivation=rf"{TIMES.join(par(c) for c in diagonal)} = {to_latex(total)}")
        step.add(matrices(*head, grid.item("bars", highlight=_merged({"cells": [{"row": i, "col": i, "role": "pivot"} for i in range(n)]}, mark))))
        step.add(paragraph(f"det.triangular.{decision['shape']}"))
        step.add(math(rf"{name} = {TIMES.join(grid.ref(i, i, True) for i in range(n))} = {trace.ref(value)}", [value]))
        step.concept("matrice-triangulaire")
        return value

    changed: dict = {}
    if method == "operation":
        op = decision["operation"]
        step.add(matrices(*head, grid.item("bars", highlight=mark)))
        mark = None
        line_axis, line_index = decision["line"]
        step.add(paragraph(f"det.operation.{op['axis']}", op=tex(operation_latex(op)), line=tex(line_label(line_axis, line_index))))
        after = apply_operation(rows, op)
        target, source, factor = op["target"], op["source"], op["factor"]
        if op["axis"] == "row":
            derivations = [rf"{to_latex(rows[target][k])} + {par(factor)} \times {par(rows[source][k])} = {to_latex(after[target][k])}" for k in range(n)]
            ids = [step.value(after[target][k], "coefficient", derivation=derivations[k]) for k in range(n)]
            grid = grid.with_row(target, after[target], ids)
            changed = {"rows": [{"row": target, "role": "changed"}]}
        else:
            derivations = [rf"{to_latex(rows[k][target])} + {par(factor)} \times {par(rows[k][source])} = {to_latex(after[k][target])}" for k in range(n)]
            ids = [step.value(after[k][target], "coefficient", derivation=derivations[k]) for k in range(n)]
            grid = grid.with_column(target, [after[k][target] for k in range(n)], ids)
            changed = {"cols": [{"col": target, "role": "changed"}]}
        rows = grid.rows
        head = [f"{name} ="]
        axis, index = decision["line"]
        step.add(paragraph(f"det.expand.after_operation.{axis}", line=tex(line_label(axis, index))))
    else:
        axis, index = decision["line"]
        if decision["zeros"] > 0:
            choice = paragraph(f"det.expand.most_zeros.{axis}", line=tex(line_label(axis, index)), count=plain(decision["zeros"]))
        else:
            choice = paragraph("det.expand.default")

    # The line expanded along is marked; a line just changed by an operation stays marked too.
    # The line being expanded along comes first: it wins where highlights overlap.
    key = "rows" if axis == "row" else "cols"
    highlight = _merged({key: [{axis: index, "role": "target"}]}, changed, mark)
    shown = matrices(*head, grid.item("bars", highlight=highlight))
    if method == "operation":
        step.add(shown)
    else:
        # A minor (`lead`) shows where it is extracted from before saying how it is expanded.
        step.add(*((shown, choice) if lead else (choice, shown)))

    symbolic, numeric, plain_terms, refs, total = [], [], [], [], Integer(0)
    for i, j in expansion_terms(rows, axis, index):
        coefficient = rows[i][j]
        delta = rf"\Delta_{{{i + 1},{j + 1}}}"
        child = step.child("det.minor")
        child.collapsed = depth >= fold_from
        child.concept("mineur")
        struck = grid.item("bars", highlight={"rows": [{"row": i, "role": "rejected"}], "cols": [{"col": j, "role": "rejected"}]})
        minor_value = explain(child, grid.minor(i, j), delta, depth=depth + 1, fold_from=fold_from, lead=(struck, r"\longrightarrow"))
        child.title = text("det.minor.title", delta=tex(delta), row=plain(i + 1), col=plain(j + 1), value=val(minor_value))
        minor = trace.values[minor_value]
        minor_exact = grid.minor(i, j).matrix().det(method="berkowitz")
        sign = -1 if (i + j) % 2 else 1
        total += sign * coefficient * minor_exact
        symbolic.append(rf"(-1)^{{{i + 1}+{j + 1}}} \times {grid.ref(i, j, True)} \times {delta}")
        joiner = ("-" if sign < 0 else "") if not numeric else ("-" if sign < 0 else "+")
        minor_ref = trace.ref(minor_value)
        minor_latex = minor["latex"]
        wrap = minor_latex.startswith("-") or expand(minor_exact).is_Add
        numeric.append(rf"{joiner} {grid.ref(i, j, True)} \times {_wrapped(minor_ref, wrap)}")
        plain_terms.append(rf"{joiner} {par(coefficient)} \times {_wrapped(minor_latex, wrap)}")
        refs.append(minor_value)

    total = expand(total)
    value = step.value(total, "determinant", derivation=rf"{' '.join(plain_terms).strip()} = {to_latex(total)}")
    step.add(math(rf"{name} = {' + '.join(symbolic)}"))
    step.add(math(rf"{name} = {' '.join(numeric).strip()} = {trace.ref(value)}", [*refs, value]))
    step.add(paragraph("det.minors.below"))
    step.concept("developpement-determinant", "mineur", "cofacteur")
    return value

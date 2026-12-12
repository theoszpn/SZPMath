"""Least squares by the normal equations (SPEC §11.7): the matrices `X` and `Y`, `X^TX` and `X^TY`
entry by entry, the inverse, and the coefficients `(X^TX)^{-1} X^TY`.

Everything is exact. A page calls these in order and writes its own sentences around them.
"""

from __future__ import annotations

from sympy import Expr, Integer, Matrix

from ..trace.matrices import Grid, matrices
from ..trace.model import Step, Trace, callout, paragraph
from . import inverse as inverse_method
from .decimales import Decimals
from .descriptive import TIMES, Series, Stat, indexed, number, total

XTX = "X^TX"
XTY = "X^TY"
INVERSE = r"\left(X^TX\right)^{-1}"


def design(trace: Trace, dec: Decimals, xs: list[Series], y: Series) -> tuple[Grid, Grid]:
    """`X` (a first column of ones, then one column per explanatory variable) and `Y`, on the data's own values."""
    one = dec.value(trace, Integer(1), "constant", style="exact")
    x = Grid(trace, [[Integer(1), *[s.values[i] for s in xs]] for i in range(y.n)], [[one, *[s.ids[i] for s in xs]] for i in range(y.n)])
    return x, Grid(trace, [[v] for v in y.values], [[i] for i in y.ids])


def _sum_of_products(dec: Decimals, label: str, first: list[Expr], second: list[Expr] | None, value: Expr) -> str:
    if second is None:
        terms = [number(dec, u) for u in first]
    else:
        terms = [f"{number(dec, u)}{TIMES}{number(dec, v)}" for u, v in zip(first, second, strict=True)]
    return rf"{label} = {total(terms, 6)} = {dec.exact(value)}"


def normal(step: Step, dec: Decimals, x: Grid, y: Grid, xs: list[Series], y_name: str = "y") -> tuple[Grid, Grid]:
    """`X^TX` and `X^TY`: every entry is a sum over the observations, kept with its computation."""
    n, width = x.n, x.p
    cols = [[x.rows[i][j] for i in range(n)] for j in range(width)]
    target = [row[0] for row in y.rows]
    terms = [None, *[indexed(s.name) for s in xs]]
    xtx_rows, xtx_ids = [], []
    for j in range(width):
        row, ids = [], []
        for k in range(width):
            value = sum((a * b for a, b in zip(cols[j], cols[k], strict=True)), Integer(0))
            if j == 0 and k == 0:
                derivation = rf"n = {n}"
            elif j == 0 or k == 0:
                derivation = _sum_of_products(dec, rf"\sum {terms[max(j, k)]}", cols[max(j, k)], None, value)
            elif j == k:
                derivation = _sum_of_products(dec, rf"\sum {terms[j]}^2", cols[j], cols[j], value)
            else:
                derivation = _sum_of_products(dec, rf"\sum {terms[j]}\,{terms[k]}", cols[j], cols[k], value)
            row.append(value)
            # The matrix is symmetric: the entry below the diagonal is the value already computed above it.
            ids.append(xtx_ids[k][j] if k < j else dec.value(step, value, "sum", derivation, style="exact"))
        xtx_rows.append(row)
        xtx_ids.append(ids)
    xty_rows, xty_ids = [], []
    for j in range(width):
        value = sum((a * b for a, b in zip(cols[j], target, strict=True)), Integer(0))
        label = rf"\sum {indexed(y_name)}" if j == 0 else rf"\sum {terms[j]}\,{indexed(y_name)}"
        derivation = _sum_of_products(dec, label, target, None, value) if j == 0 else _sum_of_products(dec, label, cols[j], target, value)
        xty_rows.append([value])
        xty_ids.append([dec.value(step, value, "sum", derivation, style="exact")])
    return Grid(step.trace, xtx_rows, xtx_ids), Grid(step.trace, xty_rows, xty_ids)


def invert(step: Step, dec: Decimals, xtx: Grid) -> dict:
    """The inverse of `X^TX`: by the comatrix up to order 3, given beyond (as the course leaves it to software).

    Returns what `methods/inverse.explain` returns; `inverse` is None when `X^TX` is not invertible.
    """
    write = lambda owner, expr, role, derivation: dec.value(owner, expr, role, derivation, style="exact")
    if xtx.n <= inverse_method.MAX_ORDER:
        return inverse_method.explain(step, xtx, XTX, transpose="T", write=write)
    matrix = Matrix(xtx.rows)
    determinant = matrix.det(method="berkowitz")
    det_id = dec.value(step, determinant, "determinant", style="exact")
    out: dict = {"det": det_id, "determinant": determinant, "tcom": None, "inverse": None}
    if determinant == 0:
        return out
    rows = matrix.inv().tolist()
    out["inverse"] = Grid(step.trace, rows, [[dec.value(step, c, "inverse_entry", style="exact") for c in row] for row in rows])
    step.add(paragraph("ma.inverse.given"), matrices(f"{INVERSE} =", out["inverse"].item()), callout("remark", "ma.inverse.given.check"))
    return out


def coefficients(step: Step, dec: Decimals, inverse: Grid, xty: Grid) -> list[Stat]:
    """`\\hat\\beta = (X^TX)^{-1} X^TY`, one coefficient per row of the inverse."""
    out = []
    for j in range(inverse.n):
        value = sum((inverse.rows[j][k] * xty.rows[k][0] for k in range(inverse.n)), Integer(0))
        terms = [f"{number(dec, inverse.rows[j][k])}{TIMES}{number(dec, xty.rows[k][0])}" for k in range(inverse.n)]
        derivation = rf"\hat\beta_{j} = {' + '.join(terms)} = {dec.exact(value)}"
        out.append(Stat(dec.value(step, value, "coefficient", derivation, style="exact", concepts=("coefficient-de-regression",)), value))
    return out

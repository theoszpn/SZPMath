"""The inverse of a matrix of order 2 or 3 by the comatrix, written inside another page's step.

`explain` adds three foldable children to the host step: the determinant (by `methods/determinant`),
the comatrix cofactor by cofactor, then the transposition and the division. The Inverse page keeps
its own longer walk-through; this one is for pages where the inverse is a means, not the subject
(the normal equations of a regression).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from sympy import Expr, Matrix, cancel, expand

from ..printing import to_latex
from ..trace.matrices import Grid, matrices, par
from ..trace.model import Step, math, paragraph, tex, text, val
from . import determinant as det_method

TIMES = r" \times "
MAX_ORDER = 3
Writer = Callable[[Any, Expr, str, str | None], str]


def _plain(owner: Any, expr: Expr, role: str, derivation: str | None) -> str:
    return owner.value(expr, role, derivation=derivation)


def _cofactor(rows: list[list[Expr]], i: int, j: int) -> tuple[Expr, str]:
    """The cofactor at (i, j) and the LaTeX of its computation."""
    n = len(rows)
    sign = rf"(-1)^{{{i + 1}+{j + 1}}}"
    if n == 2:
        entry = rows[1 - i][1 - j]
        value = expand((-1) ** (i + j) * entry)
        return value, rf"{sign}{TIMES}{par(entry)} = {to_latex(value)}"
    (a, b), (c, d) = [[rows[r][k] for k in range(n) if k != j] for r in range(n) if r != i]
    minor = expand(a * d - b * c)
    value = expand((-1) ** (i + j) * minor)
    return value, rf"{sign}{TIMES}\left({par(a)}{TIMES}{par(d)} - {par(b)}{TIMES}{par(c)}\right) = {sign}{TIMES}{par(minor)} = {to_latex(value)}"


def explain(step: Step, grid: Grid, name: str, *, transpose: str = "T", write: Writer = _plain) -> dict:
    """Writes into `step` how the inverse of `grid` is found. `name` is the LaTeX of the matrix (`X^TX`).

    transpose  "T" writes `\\operatorname{com}(A)^T` (second-year course), "t" writes `{}^t\\operatorname{com}(A)`.
    write      creates a value: `(owner, expr, role, derivation) -> id` (a page may show decimals).

    Returns `{"det": value id, "determinant": Expr, "tcom": Grid | None, "inverse": Grid | None}`;
    the inverse is None when the determinant is zero.
    """
    trace, rows, n = step.trace, grid.rows, grid.n
    assert grid.p == n and 2 <= n <= MAX_ORDER
    det_name = rf"\det\left({name}\right)"
    com_name = rf"\operatorname{{com}}\left({name}\right)"
    tcom_name = rf"{com_name}^T" if transpose == "T" else rf"{{}}^t{com_name}"
    inverse_name = rf"\left({name}\right)^{{-1}}" if len(name) > 1 else rf"{name}^{{-1}}"

    first = step.child("inv.determinant")
    det_id = det_method.explain(first, grid, det_name)
    determinant = expand(Matrix(rows).det(method="berkowitz"))
    first.title = text("inv.det.title", name=tex(det_name), value=val(det_id))
    first.concept("determinant", "matrice-inversible")
    out: dict = {"det": det_id, "determinant": determinant, "tcom": None, "inverse": None}
    if determinant == 0:
        first.add(paragraph("inv.det.zero", name=tex(name)))
        return out
    first.add(paragraph("inv.det.nonzero", name=tex(name)))

    second = step.child("inv.comatrix")
    second.title = text("inv.comatrix.title", name=tex(com_name))
    second.collapsed = n > 2
    second.concept("comatrice", "cofacteur")
    com_rows, com_ids = [], []
    for i in range(n):
        pairs = [_cofactor(rows, i, j) for j in range(n)]
        com_rows.append([value for value, _ in pairs])
        com_ids.append([write(second, value, "cofactor", derivation) for value, derivation in pairs])
    com = Grid(trace, com_rows, com_ids)
    second.add(paragraph(f"inv.comatrix.order{n}"), matrices(f"{com_name} =", com.item()), paragraph("inv.comatrix.inspect"))
    tcom = com.transpose()

    third = step.child("inv.divide")
    third.title = text("inv.divide.title", name=tex(inverse_name))
    third.concept("matrice-inversible", "transposee", "comatrice")
    inverse_rows = [[cancel(tcom.rows[i][j] / determinant) for j in range(n)] for i in range(n)]
    derivations = [[rf"\frac{{{to_latex(tcom.rows[i][j])}}}{{{to_latex(determinant)}}} = {to_latex(inverse_rows[i][j])}" for j in range(n)] for i in range(n)]
    inverse = Grid(trace, inverse_rows, [[write(third, inverse_rows[i][j], "inverse_entry", derivations[i][j]) for j in range(n)] for i in range(n)])
    third.add(
        paragraph("inv.divide.intro"),
        math(rf"{inverse_name} = \frac{{1}}{{{det_name}}}\,{tcom_name}"),
        matrices(f"{inverse_name} =", rf"\frac{{1}}{{{trace.ref(det_id)}}}", tcom.item(), "=", inverse.item()),
    )
    out.update(tcom=tcom, inverse=inverse)
    return out

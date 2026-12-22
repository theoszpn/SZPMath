"""Inverse of a square matrix (SPEC §11.2, §12.1), by three methods:

- `comatrice` (the course): det(A), the comatrix cofactor by cofactor, its transpose, the division;
- `systeme` (the course): the system AX = B with a literal right-hand side, then the inverse is read
  from the coefficients of the b_i. The elimination is the one of the Gauss page (`pivot_gauss._run`);
- `gauss-jordan` (outside the course): row operations on (A | I) until the left block is I.

Every method ends with the same conclusion and the check A A^-1 = I. The solver returns data only.
"""

from __future__ import annotations

import random

from sympy import Expr, Integer, Matrix, Symbol, cancel, diff, expand, srepr, sympify

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import determinant as det_method
from ...parsing import parse_expression
from ...printing import to_latex
from ...trace.matrices import Grid, matrices, matrix_latex, par, parse_matrix
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val
from . import pivot_gauss

PAGE = "inverse"
MAX_ORDER = 4
METHODS = ("comatrice", "systeme", "gauss-jordan")
TIMES = r" \times "


# ---------------------------------------------------------------------------
# Exact reference values
# ---------------------------------------------------------------------------

def _parse(matrix: object) -> list[list[Expr]]:
    rows = parse_matrix(matrix, max_rows=MAX_ORDER, max_cols=MAX_ORDER, square=True)
    if len(rows) < 2:
        raise InvalidInput("inverse.error.too_small", field="matrix")
    return rows


def _det(rows: list[list[Expr]]) -> Expr:
    return expand(Matrix(rows).det(method="berkowitz"))


def _minors(rows: list[list[Expr]]) -> list[list[Expr]]:
    matrix, n = Matrix(rows), len(rows)
    return [[expand(matrix.minor_submatrix(i, j).det(method="berkowitz")) for j in range(n)] for i in range(n)]


def _cofactors(rows: list[list[Expr]]) -> list[list[Expr]]:
    return [[(-1) ** (i + j) * c for j, c in enumerate(row)] for i, row in enumerate(_minors(rows))]


def _inverse(rows: list[list[Expr]]) -> list[list[Expr]]:
    det, cof, n = _det(rows), _cofactors(rows), len(rows)
    return [[cancel(cof[j][i] / det) for j in range(n)] for i in range(n)]


def _zero(expr: Expr) -> bool:
    return cancel(expr) == 0


def _is_singular(det: Expr) -> bool:
    return bool(det.is_number and det == 0)


def _same(first: list[list[Expr]], second: list[list[Expr]]) -> bool:
    return len(first) == len(second) and all(len(a) == len(b) and all(_zero(x - y) for x, y in zip(a, b, strict=True)) for a, b in zip(first, second, strict=True))


def _srepr(rows: list[list[Expr]]) -> list[list[str]]:
    return [[srepr(c) for c in row] for row in rows]


# ---------------------------------------------------------------------------
# Small LaTeX helpers
# ---------------------------------------------------------------------------

def _row(i: int) -> str:
    return f"L_{{{i + 1}}}"


def _negative(expr: Expr) -> bool:
    return bool((expr.is_number and expr < 0) or to_latex(expr).startswith("-"))


def _scaled(magnitude: Expr, label: str) -> str:
    """A positive coefficient times a label: `3L_1`, `\\left(a+b\\right)b_2`, `b_1`."""
    if magnitude == 1:
        return label
    latex = to_latex(magnitude)
    return rf"\left({latex}\right){label}" if magnitude.is_Add else f"{latex}{label}"


def _combination(coefficients: list[Expr], labels: list[str]) -> str:
    """`2b_1 - b_2 + \\frac{1}{3}b_3`, signs handled."""
    out = ""
    for c, label in zip(coefficients, labels, strict=True):
        if c == 0:
            continue
        negative = _negative(c)
        body = _scaled(-c if negative else c, label)
        out += (("-" if negative else "") if not out else (" - " if negative else " + ")) + body
    return out or "0"


def _wrapped_ref(trace: Trace, value_id: str, expr: Expr) -> str:
    """Clickable LaTeX of a value, in parentheses when it is negative or a sum."""
    ref = trace.ref(value_id)
    return rf"\left({ref}\right)" if par(expr).startswith(r"\left(") else ref


def _signs(n: int) -> str:
    body = r" \\ ".join(" & ".join("+" if (i + j) % 2 == 0 else "-" for j in range(n)) for i in range(n))
    return rf"\begin{{pmatrix}} {body} \end{{pmatrix}}"


# ---------------------------------------------------------------------------
# The solver
# ---------------------------------------------------------------------------

@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    method = input.get("method", "comatrice")
    if method not in METHODS:
        raise InvalidInput("inverse.error.method", field="method")
    rows = _parse(input.get("matrix"))
    n = len(rows)
    trace = Trace(PAGE, {"matrix": input["matrix"], "method": method}, options.get("locale", "fr"))
    grid = Grid.from_input(trace, rows, "entry")
    det = _det(rows)
    parametric = not det.is_number

    trace.intro = [paragraph("inverse.intro", n=plain(n)), matrices("A =", grid.item())]
    if method == "gauss-jordan":
        trace.intro.insert(0, callout("hors-programme", "inverse.gj.note"))

    runner = {"comatrice": _by_cofactors, "systeme": _by_system, "gauss-jordan": _by_gauss_jordan}[method]
    info = runner(trace, grid, det)

    inverse = info["inverse"]
    if inverse is None:
        trace.conclusion = [result("inverse.conclusion.singular", tone="rejected")]
    else:
        _finish(trace, grid, inverse, info, parametric, method)
    trace.summary = {
        "order": n,
        "determinant": srepr(det),
        "invertible": inverse is not None,
        "inverse": _srepr(inverse.rows) if inverse else None,
        "comatrix": _srepr(_cofactors(rows)) if inverse else None,
    }
    trace.questions = _questions(n, method, info, parametric)
    return trace.to_dict()


# ----- Method 1: the comatrix -----------------------------------------------

def _by_cofactors(trace: Trace, grid: Grid, det: Expr) -> dict:
    n = grid.n
    info: dict = {"inverse": None}
    phase = trace.phase("determinant", "inverse.phase.determinant")
    step = trace.step("inverse.determinant", phase)
    step.title = text("inverse.step.determinant")
    det_id = det_method.explain(step, grid, r"\det(A)")
    info["det_step"] = step.id

    verdict = trace.step("inverse.invertible", phase)
    verdict.title = text("inverse.step.invertible")
    verdict.concept("matrice-inversible", "determinant")
    info["invertible_step"] = verdict.id
    if _is_singular(det):
        verdict.add(paragraph("inverse.det.zero", value=val(det_id)))
        return info
    if det.is_number:
        verdict.add(paragraph("inverse.det.nonzero", value=val(det_id)))
    else:
        verdict.add(paragraph("inverse.det.parameter", value=val(det_id)), callout("remark", "inverse.parameter"))

    # ----- the comatrix, one cofactor per position -----
    phase = trace.phase("comatrice", "inverse.phase.comatrice")
    step = trace.step("inverse.comatrix", phase)
    step.title = text("inverse.step.comatrix")
    step.concept("comatrice", "cofacteur", "mineur")
    step.add(paragraph("inverse.comatrix.intro"), paragraph("inverse.comatrix.signs"), matrices(_signs(n)))
    info["comatrix_step"] = step.id
    cof_rows: list[list[Expr]] = []
    cof_ids: list[list[str]] = []
    for i in range(n):
        cof_rows.append([])
        cof_ids.append([])
        for j in range(n):
            child = step.child("inverse.cofactor")
            child.collapsed = True
            child.concept("cofacteur", "mineur")
            delta = rf"\Delta_{{{i + 1},{j + 1}}}"
            struck = grid.item("bars", highlight={"rows": [{"row": i, "role": "rejected"}], "cols": [{"col": j, "role": "rejected"}]})
            minor_id = det_method.explain(child, grid.minor(i, j), delta, depth=0, fold_from=0, lead=(struck, r"\longrightarrow"))
            minor = expand(Matrix(grid.minor(i, j).rows).det(method="berkowitz"))
            cofactor = (-1) ** (i + j) * minor
            sign = rf"(-1)^{{{i + 1}+{j + 1}}}"
            name = rf"A_{{{i + 1},{j + 1}}}"
            cof_id = child.value(cofactor, "cofactor", derivation=rf"{sign}{TIMES}{par(minor)} = {to_latex(cofactor)}")
            child.add(paragraph("inverse.cofactor.sign", sign=tex(sign), i=plain(i + 1), j=plain(j + 1)))
            child.add(math(rf"{name} = {sign}{TIMES}{_wrapped_ref(trace, minor_id, minor)} = {trace.ref(cof_id)}", [minor_id, cof_id]))
            child.title = text("inverse.cofactor.title", a=tex(name), value=val(cof_id))
            cof_rows[i].append(cofactor)
            cof_ids[i].append(cof_id)
    com = Grid(trace, cof_rows, cof_ids)
    step.add(matrices(r"\mathrm{com}(A) =", com.item()), paragraph("inverse.comatrix.below"))

    # ----- transpose, then divide -----
    phase = trace.phase("inverse", "inverse.phase.inverse")
    transpose = trace.step("inverse.transpose", phase)
    transpose.title = text("inverse.step.transpose")
    transpose.concept("transposee", "comatrice")
    tcom = com.transpose()
    transpose.add(
        paragraph("inverse.transpose.intro"),
        matrices(r"\mathrm{com}(A) =", com.item(), r"\quad \Longrightarrow \quad {}^t\mathrm{com}(A) =", tcom.item()),
        callout("warning", "inverse.transpose.warning"),
    )

    divide = trace.step("inverse.divide", phase)
    divide.title = text("inverse.step.divide")
    divide.concept("matrice-inversible", "determinant")
    inverse_rows = _inverse(grid.rows)
    unit = det == 1  # dividing by 1 changes nothing: the factor is not written, and the page says why
    derivations = [[(rf"{par(tcom.rows[i][j])} = " if unit else rf"\frac{{1}}{{{to_latex(det)}}}{TIMES}{par(tcom.rows[i][j])} = ") + to_latex(inverse_rows[i][j]) for j in range(n)] for i in range(n)]
    inverse = Grid.produced(divide, inverse_rows, "inverse", derivations)
    divide.add(
        paragraph("inverse.divide.intro"),
        math(r"A^{-1} = \frac{1}{\det(A)}\,{}^t\mathrm{com}(A)"),
        *(
            [paragraph("inverse.divide.unit", det=val(det_id)), matrices(r"A^{-1} =", tcom.item(), "=", inverse.item())]
            if unit
            else [matrices(r"A^{-1} =", rf"\frac{{1}}{{{trace.ref(det_id)}}}", tcom.item(), "=", inverse.item()), paragraph("inverse.divide.simplify")]
        ),
    )
    info["inverse"] = inverse
    info["inverse_step"] = divide.id
    return info


# ----- Method 2: the system AX = B ------------------------------------------

def _by_system(trace: Trace, grid: Grid, det: Expr) -> dict:
    n = grid.n
    info: dict = {"inverse": None}
    b = [Symbol(f"b_{i + 1}") for i in range(n)]
    augmented = [[*row, b[i]] for i, row in enumerate(grid.rows)]
    start = list(trace.intro)
    pivot_gauss._run(trace, augmented, "gauss")
    # The Gauss page's own opening is replaced by this page's; its system block is kept.
    trace.intro = [*start, paragraph("inverse.system.intro"), trace.intro[-1]]
    unique = trace.summary.get("nature") == "unique" and trace.summary.get("rank") == n
    solution = {int(c): sympify(v) for c, v in trace.summary.get("solution", {}).items()}
    trace.conclusion = []
    trace.questions = []

    if not unique or len(solution) != n:
        phase = trace.phase("lecture", "inverse.phase.lecture.singular")
        step = trace.step("inverse.system_singular", phase)
        step.title = text("inverse.step.system.singular")
        step.concept("matrice-inversible", "systeme-lineaire")
        step.add(paragraph("inverse.system.singular"))
        info["invertible_step"] = step.id
        return info

    phase = trace.phase("lecture", "inverse.phase.lecture")
    step = trace.step("inverse.system_read", phase)
    step.title = text("inverse.step.system.read")
    step.concept("matrice-inversible", "produit-matriciel")
    inverse_rows = [[cancel(diff(solution[i], b[j])) for j in range(n)] for i in range(n)]
    labels = [to_latex(s) for s in b]
    derivations = [[rf"x_{{{i + 1}}} = {to_latex(expand(solution[i]))} \;\Longrightarrow\; {to_latex(inverse_rows[i][j])}" for j in range(n)] for i in range(n)]
    inverse = Grid.produced(step, inverse_rows, "inverse", derivations)
    step.add(paragraph("inverse.read.intro"))
    for i in range(n):
        step.add(math(rf"x_{{{i + 1}}} = {_combination(inverse_rows[i], labels)}"))
    column = matrix_latex([[s] for s in b])
    step.add(
        paragraph("inverse.read.matrix"),
        matrices(r"X = ", inverse.item(), column),
        matrices(r"A^{-1} =", inverse.item()),
    )
    info["inverse"] = inverse
    info["inverse_step"] = step.id
    return info


# ----- Method 3: Gauss-Jordan on (A | I) --------------------------------------

def _op_latex(i: int, factor: Expr, k: int) -> str:
    """`L_i <- L_i - factor L_k`, the sign written outside."""
    negative = _negative(factor)
    return rf"{_row(i)} \leftarrow {_row(i)} {'+' if negative else '-'} {_scaled(-factor if negative else factor, _row(k))}"


def _by_gauss_jordan(trace: Trace, grid: Grid, det: Expr) -> dict:
    n = grid.n
    info: dict = {"inverse": None}
    identity = Grid.from_input(trace, [[Integer(1 if i == j else 0) for j in range(n)] for i in range(n)], "identity")
    state = grid.augmented_with(identity)
    rows, ids = state.rows, state.ids
    trace.intro.append(paragraph("inverse.gj.intro"))
    trace.intro.append(matrices(rf"(A \mid I_{{{n}}}) =", state.item(augmented=n)))
    phase = trace.phase("reduction", "inverse.phase.reduction")
    shown = lambda highlight=None: Grid(trace, rows, ids).item(augmented=n, highlight=highlight)

    for k in range(n):
        candidates = [i for i in range(k, n) if not _zero(rows[i][k])]
        if not candidates:
            stuck = trace.step("inverse.gj_stuck", phase)
            stuck.title = text("inverse.gj.stuck.title", col=plain(k + 1))
            stuck.concept("matrice-inversible", "pivot")
            stuck.add(
                paragraph("inverse.gj.stuck", col=plain(k + 1), row=tex(_row(k))),
                matrices(shown({"cells": [{"row": i, "col": k, "role": "rejected"} for i in range(k, n)]})),
                paragraph("inverse.gj.stuck.conclusion"),
            )
            info["invertible_step"] = stuck.id
            return info

        step = trace.step("inverse.gj_column", phase)
        step.title = text("inverse.gj.column.title", col=plain(k + 1))
        step.concept("pivot", "operation-elementaire")
        target = tex(_row(k))
        if rows[k][k] == 1:
            chosen, rule = k, "keep_unit"
        elif any(rows[i][k] == 1 for i in candidates):
            chosen, rule = next(i for i in candidates if rows[i][k] == 1), "swap_unit"
        elif k in candidates:
            chosen, rule = k, "keep"
        else:
            chosen, rule = candidates[0], "swap_zero"
        step.add(paragraph(f"inverse.gj.pivot.{rule}", col=plain(k + 1), p=val(ids[chosen][k]), row=tex(_row(chosen)), target=target))
        if chosen != k:
            rows[k], rows[chosen] = rows[chosen], rows[k]
            ids[k], ids[chosen] = ids[chosen], ids[k]
            step.add(math(rf"{_row(k)} \leftrightarrow {_row(chosen)}"), matrices(shown({"rows": [{"row": k, "role": "changed"}, {"row": chosen, "role": "changed"}]})))

        changed: list[int] = []
        pivot = rows[k][k]
        if pivot != 1:
            if pivot == -1:
                op = rf"{_row(k)} \leftarrow -{_row(k)}"
            elif _negative(pivot):
                op = rf"{_row(k)} \leftarrow -\frac{{1}}{{{to_latex(-pivot)}}}{_row(k)}"
            else:
                op = rf"{_row(k)} \leftarrow \frac{{1}}{{{to_latex(pivot)}}}{_row(k)}"
            new = [cancel(c / pivot) for c in rows[k]]
            ids[k] = [step.value(v, "coefficient", derivation=rf"\frac{{{to_latex(c)}}}{{{to_latex(pivot)}}} = {to_latex(v)}") for c, v in zip(rows[k], new, strict=True)]
            rows[k] = new
            step.add(paragraph("inverse.gj.normalize", p=tex(pivot), row=target), math(op))
            changed.append(k)

        eliminated = [i for i in range(n) if i != k and not _zero(rows[i][k])]
        operations: list[dict] = []
        for i in eliminated:
            factor = rows[i][k]
            new = [cancel(c - factor * d) for c, d in zip(rows[i], rows[k], strict=True)]
            ids[i] = [
                step.value(v, "coefficient", derivation=rf"{to_latex(c)} - {par(factor)}{TIMES}{par(d)} = {to_latex(v)}")
                for c, d, v in zip(rows[i], rows[k], new, strict=True)
            ]
            rows[i] = new
            operations.append(math(_op_latex(i, factor, k)))
            changed.append(i)
        if eliminated:
            # The sentence first, then the operations it announces.
            step.add(paragraph("inverse.gj.eliminate", col=plain(k + 1)), *operations)
        step.add(matrices(shown({"cells": [{"row": k, "col": k, "role": "pivot"}], "rows": [{"row": i, "role": "changed"} for i in changed]})))

    phase = trace.phase("lecture", "inverse.phase.lecture")
    read = trace.step("inverse.gj_read", phase)
    read.title = text("inverse.step.gj.read")
    read.concept("matrice-inversible", "matrice-identite")
    inverse = Grid(trace, [row[n:] for row in rows], [row[n:] for row in ids])
    read.add(paragraph("inverse.gj.read"), matrices(rf"(I_{{{n}}} \mid A^{{-1}}) =", shown()), matrices(r"A^{-1} =", inverse.item()))
    info["inverse"] = inverse
    info["inverse_step"] = read.id
    return info


# ----- Common ending ------------------------------------------------------------

def _finish(trace: Trace, grid: Grid, inverse: Grid, info: dict, parametric: bool, method: str) -> None:
    """The check A A^-1 = I, the alternative, the conclusion."""
    n = grid.n
    product = Matrix(grid.rows) * Matrix(inverse.rows)
    product_rows = [[cancel(product[i, j]) for j in range(n)] for i in range(n)]
    derivations = []
    for i in range(n):
        line = []
        for j in range(n):
            terms = " + ".join(rf"{par(grid.rows[i][k])}{TIMES}{par(inverse.rows[k][j])}" for k in range(n))
            line.append(rf"{terms} = {to_latex(product_rows[i][j])}")
        derivations.append(line)
    phase = trace.phase("verification", "inverse.phase.verification")
    step = trace.step("inverse.check", phase)
    step.title = text("inverse.step.check")
    step.concept("produit-matriciel", "matrice-identite")
    shown = Grid.produced(step, product_rows, "check", derivations)
    step.add(
        paragraph("inverse.check.intro"),
        matrices(r"A A^{-1} =", grid.item(), r"\times", inverse.item(), "=", shown.item(), rf"= I_{{{n}}}"),
        paragraph("inverse.check.ok"),
        callout("alternative", f"inverse.alternative.{method}"),
    )
    trace.conclusion = [result("inverse.conclusion", inverse=tex(r"A^{-1} = " + matrix_latex(inverse.rows)))]
    if parametric:
        trace.conclusion.append(callout("remark", "inverse.conclusion.parameter"))


def _questions(n: int, method: str, info: dict, parametric: bool) -> list[dict]:
    questions = [
        {"id": "determinant", "kind": "inverse.determinant", "stepId": info.get("det_step"), "answerType": "expression", "prompt": text("inverse.q.determinant"), "decomposes": False},
    ]
    if not parametric:
        questions.append({
            "id": "invertible", "kind": "inverse.invertible", "stepId": info.get("invertible_step"), "answerType": "choice", "prompt": text("inverse.q.invertible"),
            "options": [{"id": "yes", "key": "inverse.q.invertible.yes"}, {"id": "no", "key": "inverse.q.invertible.no"}], "decomposes": False,
        })
    if info["inverse"] is not None:
        shape = {"rows": n, "cols": n}
        if method == "comatrice":
            questions.append({"id": "comatrix", "kind": "inverse.comatrix", "stepId": info.get("comatrix_step"), "answerType": "matrix", "prompt": text("inverse.q.comatrix"), "shape": shape, "decomposes": False})
        questions.append({"id": "inverse", "kind": "inverse.inverse", "stepId": info.get("inverse_step"), "answerType": "matrix", "prompt": text("inverse.q.inverse"), "shape": shape, "decomposes": False})
    return questions


# ---------------------------------------------------------------------------
# Practice: checking and generation
# ---------------------------------------------------------------------------

def _names(rows: list[list[Expr]]) -> dict:
    return {symbol.name: symbol for row in rows for c in row for symbol in c.free_symbols}


def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    if wrong:
        out["wrong"] = wrong
    return out


def _differences(student: list[list[Expr]], expected: list[list[Expr]]) -> list[str]:
    return [f"{i},{j}" for i, row in enumerate(expected) for j, c in enumerate(row) if not _zero(student[i][j] - c)]


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, or `incorrect` with a note when the mistake is a known one."""
    rows = _parse(context.get("matrix"))
    n = len(rows)
    det = _det(rows)

    if kind == "inverse.determinant":
        given = parse_expression(str(answer.get("value", "")), names=_names(rows), field="value")
        if _zero(given - det):
            return _verdict("correct")
        return _verdict("incorrect", "inverse.check.determinant_sign" if _zero(given + det) else "inverse.check.determinant", ["value"])

    if kind == "inverse.invertible":
        expected = "no" if _is_singular(det) else "yes"
        if answer.get("choice") == expected:
            return _verdict("correct")
        return _verdict("incorrect", "inverse.check.invertible")

    if kind in ("inverse.comatrix", "inverse.inverse"):
        if kind == "inverse.inverse" and _is_singular(det):
            raise InvalidInput("inverse.check.singular", field="kind")
        student = parse_matrix(answer.get("matrix"), "matrix", max_rows=MAX_ORDER, max_cols=MAX_ORDER)
        if len(student) != n or len(student[0]) != n:
            return _verdict("incorrect", "inverse.check.shape")
        cof = _cofactors(rows)
        transposed = [list(column) for column in zip(*cof, strict=True)]
        if kind == "inverse.comatrix":
            if _same(student, cof):
                return _verdict("correct")
            if _same(student, _minors(rows)):
                return _verdict("incorrect", "inverse.check.comatrix_signs", _differences(student, cof))
            if _same(student, transposed):
                return _verdict("incorrect", "inverse.check.comatrix_transposed", _differences(student, cof))
            return _verdict("incorrect", "inverse.check.comatrix", _differences(student, cof))
        expected = _inverse(rows)
        if _same(student, expected):
            return _verdict("correct")
        if _same(student, [[cancel(c / det) for c in row] for row in cof]):
            return _verdict("incorrect", "inverse.check.inverse_transpose", _differences(student, expected))
        if _same(student, transposed):
            return _verdict("incorrect", "inverse.check.inverse_divide", _differences(student, expected))
        return _verdict("incorrect", "inverse.check.inverse", _differences(student, expected))

    raise InvalidInput("inverse.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Small integers, and an inverse a student can write by hand. Level 3 includes singular matrices."""
    rng = random.Random(seed)

    def draw(n: int, low: int, high: int) -> list[list[int]]:
        return [[rng.randint(low, high) for _ in range(n)] for _ in range(n)]

    singular = level >= 3 and rng.random() < 0.25  # decided once, so rejected draws do not bias it
    while True:
        if level <= 1:
            rows = draw(2, -4, 4)
            ok = abs(Matrix(rows).det()) in (1, 2)
        elif level == 2:
            rows = draw(3, -3, 3)
            ok = 1 <= abs(Matrix(rows).det()) <= 4
        elif singular:
            # A singular matrix: the third row combines the first two.
            rows = draw(3, -3, 3)
            a, b = rng.choice([-1, 1, 2]), rng.choice([-1, 1, 2])
            rows[2] = [a * x + b * y for x, y in zip(rows[0], rows[1], strict=True)]
            ok = Matrix(rows[:2]).rank() == 2 and Matrix(rows).det() == 0
        else:
            rows = draw(3, -4, 4)
            ok = 5 <= abs(Matrix(rows).det()) <= 15
        if ok:
            return {"matrix": [[str(c) for c in row] for row in rows], "method": "comatrice"}

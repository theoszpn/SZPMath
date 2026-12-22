"""Diagonalisation of a square matrix (SPEC §11.2, §12.1).

The method (digest M6.2), for a real matrix `A` of order 2 to 4 with rational entries:
1. the characteristic polynomial `P_A(λ) = det(A - λI)`, computed by the shared determinant method
   and kept factorised;
2. the eigenvalues: its real roots with their multiplicities, in increasing order;
3. one eigenspace per eigenvalue: the homogeneous system `(A - λ_0 I)X = 0` is solved by the Gauss
   elimination of the Gauss page (`explain_system`), then the free unknowns are factored out;
4. A is diagonalisable exactly when each eigenspace has the dimension of the multiplicity;
5. `D` (eigenvalues, repeated, increasing) and `P` (eigenvectors, same order), `D = P^{-1}AP`,
   `AP = PD`, and `A^n = P D^n P^{-1}`.

Roots stay exact: a factor of degree 2 with a positive discriminant gives surds. An irreducible
factor of degree 3 or 4 that has real roots has no usable closed form and is refused.
"""

from __future__ import annotations

import random
import re
from functools import cmp_to_key

from sympy import Expr, Integer, Matrix, Poly, Symbol, expand, eye, factor_list, ilcm, radsimp, simplify, sqrt, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import determinant as method
from ...parsing import parse_expression
from ...printing import to_latex
from ...trace.matrices import Grid, matrices, matrix_latex, par, parse_matrix
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val
from .pivot_gauss import explain_system

PAGE = "diagonalisation"
MIN_ORDER = 2
MAX_ORDER = 4
LAMBDA = Symbol("lambda", real=True)
POWER = Symbol("n", integer=True, positive=True)
NAMES = {"l": LAMBDA, "x": LAMBDA, "t": LAMBDA}  # the spellings of the variable of P_A
_SPELLED_LAMBDA = re.compile("lambda|\u03bb", re.IGNORECASE)  # `lambda` is a Python keyword: read it as `l`


# ---------------------------------------------------------------------------
# Reading and exact values
# ---------------------------------------------------------------------------

def _parse(matrix: object) -> list[list[Expr]]:
    rows = parse_matrix(matrix, max_rows=MAX_ORDER, max_cols=MAX_ORDER, square=True)
    if len(rows) < MIN_ORDER:
        raise InvalidInput("diag.error.size", field="matrix")
    for i, row in enumerate(rows):
        for j, c in enumerate(row):
            if not c.is_Rational:
                raise InvalidInput("diag.error.entry", field=f"matrix.{i}.{j}")
    return rows


def _tidy(expr: Expr) -> Expr:
    """An exact value in its simplest form (surds rationalised)."""
    return radsimp(simplify(expr))


def _is_zero(expr: Expr) -> bool:
    return simplify(expr) == 0


def _compare(a: Expr, b: Expr) -> int:
    difference = a - b
    return 0 if _is_zero(difference) else (-1 if difference.is_negative else 1)


def _vector(entries: list[Expr]) -> str:
    return matrix_latex([[e] for e in entries])


def _times(lam: Expr) -> list[str]:
    """What is written in front of a column multiplied by `lam`: nothing for 1, a bare sign for -1."""
    return [] if lam == 1 else ["-"] if lam == -1 else [par(lam)]


def _minus_identity(lam: Expr, n: int) -> str:
    """LaTeX of `A - lam I_n`."""
    shift = "- " if lam == 1 else "+ " if lam == -1 else f"- {par(lam)} "
    return rf"A {shift}I_{{{n}}}"


def _lambda_minus(rows: list[list[Expr]], shift: Expr) -> list[list[Expr]]:
    """`A - shift·I`."""
    return [[c - shift if i == j else c for j, c in enumerate(row)] for i, row in enumerate(rows)]


def _linear(coefficients: list[Expr], symbols: list[Symbol]) -> str:
    """LaTeX of `c_1 s_1 + c_2 s_2 + ...` with the signs written as on paper."""
    pieces: list[str] = []
    for c, s in zip(coefficients, symbols, strict=True):
        if c == 0:
            continue
        negative = bool(c.is_negative) and not c.is_Add  # a sum keeps its own signs, in parentheses
        magnitude = -c if negative else c
        body = to_latex(s) if magnitude == 1 else f"{par(magnitude)} {to_latex(s)}"
        pieces.append(("-" if negative else "") + body if not pieces else (" - " if negative else " + ") + body)
    return "".join(pieces) or "0"


def _insert_before_minors(step: Step, *blocks: dict) -> None:
    """The sentence announcing the minors closes a step; what concerns the whole determinant goes before it."""
    last = step.blocks[-1] if step.blocks else None
    if last and last.get("type") == "paragraph" and last["text"]["key"] == "det.minors.below":
        step.blocks[len(step.blocks) - 1 : len(step.blocks) - 1] = list(blocks)
    else:
        step.add(*blocks)


# ---------------------------------------------------------------------------
# The mathematics, as data
# ---------------------------------------------------------------------------

def _structure(rows: list[list[Expr]]) -> dict:
    """The characteristic polynomial, its factorisation over the rationals and its real roots."""
    n = len(rows)
    poly = expand((Matrix(rows) - LAMBDA * eye(n)).det(method="berkowitz"))
    lead, raw = factor_list(poly, LAMBDA)
    factors: list[dict] = []
    for f, multiplicity in raw:
        m = int(multiplicity)
        p = Poly(f, LAMBDA)
        degree, c = p.degree(), p.LC()
        if degree == 1:
            root = -p.nth(0) / c
            lead *= c**m  # the factor is shown as (λ - root)
            factors.append({"expr": LAMBDA - root, "degree": 1, "multiplicity": m, "roots": [root], "coeffs": None})
        elif degree == 2:
            a, b, k = p.all_coeffs()
            delta = b * b - 4 * a * k
            roots = sorted([(-b - sqrt(delta)) / (2 * a), (-b + sqrt(delta)) / (2 * a)], key=cmp_to_key(_compare)) if delta > 0 else []
            factors.append({"expr": f, "degree": 2, "multiplicity": m, "roots": roots, "coeffs": (a, b, k)})
        else:
            if p.count_roots() > 0:
                raise InvalidInput("diag.error.degree", field="matrix")
            factors.append({"expr": f, "degree": degree, "multiplicity": m, "roots": [], "coeffs": None})
    factors.sort(key=lambda factor: (factor["degree"], factor["roots"][0] if factor["degree"] == 1 else 0, str(factor["expr"])))
    # Eigenvalues: every real root, increasing; a root keeps the multiplicity of its factor.
    pairs = [(r, factor["multiplicity"]) for factor in factors for r in factor["roots"]]
    eigenvalues = sorted(pairs, key=cmp_to_key(lambda x, y: _compare(x[0], y[0])))
    found = sum(m for _, m in eigenvalues)
    return {
        "n": n,
        "poly": poly,
        "lead": lead,
        "factors": factors,
        "eigenvalues": eigenvalues,
        "real": found == n,
        "missing": n - found,
    }


def _augmented(rows: list[list[Expr]], eigenvalue: Expr) -> list[list[Expr]]:
    """`[A - λ_0 I | 0]`, the homogeneous system of the eigenspace."""
    return [[*row, Integer(0)] for row in _lambda_minus(rows, eigenvalue)]


def _basis(found: dict, n: int) -> list[list[Expr]]:
    """One eigenvector per secondary unknown: the unknown factored out, the others at 0."""
    secondary = [j for j in range(n) if j not in found["principal"]]
    vectors = []
    for s in secondary:
        vector = [Integer(0)] * n
        vector[s] = Integer(1)
        for column, expression in found["expressions"].items():
            vector[column] = _tidy(expression.diff(found["symbols"][s]))
        vectors.append(vector)
    return vectors


def _bases(rows: list[list[Expr]], info: dict) -> list[list[list[Expr]]]:
    """The reference basis of every eigenspace (the one the page's explanation reads off)."""
    scratch = Trace(PAGE, {})
    out = []
    for lam, _ in info["eigenvalues"]:
        host = scratch.step("diag.scratch")
        out.append(_basis(explain_system(scratch, _augmented(rows, lam), parent=host), info["n"]))
    return out


def _diagonal(info: dict) -> list[Expr]:
    return [lam for lam, m in info["eigenvalues"] for _ in range(m)]


def _diagonalisable(info: dict, bases: list[list[list[Expr]]]) -> bool:
    return info["real"] and all(len(basis) == m for basis, (_, m) in zip(bases, info["eigenvalues"], strict=True))


def _symmetric(rows: list[list[Expr]]) -> bool:
    return Matrix(rows) == Matrix(rows).T


def _factorised(info: dict) -> str:
    lead = info["lead"]
    prefix = "" if lead == 1 else "-" if lead == -1 else to_latex(lead)
    body = " ".join(rf"\left({to_latex(f['expr'])}\right)" + (f"^{{{f['multiplicity']}}}" if f["multiplicity"] > 1 else "") for f in info["factors"])
    return prefix + body


def _product(step: Step, left: Grid, right: Grid, role: str = "result") -> Grid:
    """The matrix product, each entry a value of `step` whose derivation is its own sum."""
    rows: list[list[Expr]] = []
    derivations: list[list[str | None]] = []
    for i in range(left.n):
        row, derived = [], []
        for j in range(right.p):
            terms = [(left.rows[i][k], right.rows[k][j]) for k in range(left.p)]
            entry = _tidy(sum((a * b for a, b in terms), Integer(0)))
            shown = [(a, b) for a, b in terms if a != 0 and b != 0] or [terms[0]]
            derived.append(" + ".join(rf"{par(a)} \times {par(b)}" for a, b in shown) + rf" = {to_latex(entry)}")
            row.append(entry)
        rows.append(row)
        derivations.append(derived)
    return Grid.produced(step, rows, role, derivations)


# ---------------------------------------------------------------------------
# The solver
# ---------------------------------------------------------------------------

def _polynomial(trace: Trace, phase: str, a_grid: Grid, info: dict) -> Step:
    n, rows = info["n"], a_grid.rows
    step = trace.step("diag.polynomial", phase)
    step.title = text("diag.step.polynomial")
    step.concept("polynome-caracteristique", "matrice-identite")
    step.add(paragraph("diag.polynomial.intro", n=plain(n)))
    shifted = _lambda_minus(rows, LAMBDA)
    ids = [list(row) for row in a_grid.ids]
    for i in range(n):
        ids[i][i] = step.value(shifted[i][i], "coefficient", derivation=rf"{to_latex(rows[i][i])} - \lambda = {to_latex(shifted[i][i])}")
    grid = Grid(trace, shifted, ids)
    step.add(matrices(rf"A - \lambda I_{{{n}}} =", grid.item()))
    value = method.explain(step, grid, r"P_A(\lambda)")
    factorised = _factorised(info)
    lines: list[dict] = []
    if len(info["factors"]) == 1 and info["factors"][0]["multiplicity"] == 1 and info["lead"] == 1:
        lines = [paragraph("diag.polynomial.irreducible")]
    else:
        lines = [paragraph("diag.polynomial.factor"), math(rf"P_A(\lambda) = {trace.ref(value)} = {factorised}", [value])]
    _insert_before_minors(step, *lines)
    step.data = {"value": value}
    return step


def _eigenvalues(trace: Trace, phase: str, info: dict) -> tuple[Step, dict[Expr, str]]:
    """The roots of P_A with their multiplicities. Returns the step and the value id of each eigenvalue."""
    n = info["n"]
    step = trace.step("diag.eigenvalues", phase)
    step.title = text("diag.step.eigenvalues")
    step.concept("valeur-propre", "multiplicite")
    ids: dict[Expr, str] = {}
    step.add(paragraph("diag.eigenvalues.theorem"))

    def quadratic(a: Expr, b: Expr, c: Expr, roots: list[tuple[Expr, int]], expr: Expr) -> None:
        delta = b * b - 4 * a * c
        step.add(paragraph("diag.quadratic.intro", factor=tex(rf"{to_latex(expr)} = 0")))
        shown = rf"\Delta = b^{{2}} - 4ac = {par(b)}^{{2}} - 4 \times {par(a)} \times {par(c)}"
        d_id = step.value(delta, "discriminant", derivation=rf"{shown} = {to_latex(delta)}")
        step.add(math(rf"{shown} = {trace.ref(d_id)}", [d_id]))
        denominator = "2" if a == 1 else rf"2 \times {par(a)}"
        if delta < 0:
            step.add(paragraph("diag.quadratic.negative", delta=val(d_id)))
        elif delta == 0:
            step.add(paragraph("diag.quadratic.zero", delta=val(d_id)))
            root = roots[0][0]
            formula = rf"\lambda = \frac{{-b}}{{2a}} = \frac{{{to_latex(-b)}}}{{{denominator}}}"
            ids[root] = step.value(root, "eigenvalue", derivation=rf"{formula} = {to_latex(root)}")
            step.add(math(rf"{formula} = {trace.ref(ids[root])}", [ids[root]]))
        else:
            step.add(paragraph("diag.quadratic.positive", delta=val(d_id)))
            for (root, _), sign in zip(roots, ("-", "+"), strict=True):
                formula = rf"\lambda = \frac{{-b {sign} \sqrt{{\Delta}}}}{{2a}} = \frac{{{to_latex(-b)} {sign} \sqrt{{{to_latex(delta)}}}}}{{{denominator}}}"
                ids[root] = step.value(root, "eigenvalue", derivation=rf"{formula} = {to_latex(root)}")
                step.add(math(rf"{formula} = {trace.ref(ids[root])}", [ids[root]]))

    if n == 2:
        a, b, c = Poly(info["poly"], LAMBDA).all_coeffs()
        quadratic(a, b, c, info["eigenvalues"], info["poly"])
    else:
        for factor in info["factors"]:
            if factor["degree"] == 1:
                root = factor["roots"][0]
                ids[root] = step.value(root, "eigenvalue", derivation=rf"{to_latex(factor['expr'])} = 0 \iff \lambda = {to_latex(root)}")
                step.add(math(rf"{to_latex(factor['expr'])} = 0 \iff \lambda = {trace.ref(ids[root])}", [ids[root]]))
            elif factor["degree"] == 2:
                quadratic(*factor["coeffs"], [(r, factor["multiplicity"]) for r in factor["roots"]], factor["expr"])
            else:
                step.add(paragraph("diag.eigenvalues.no_roots", factor=tex(to_latex(factor["expr"]))))

    eigenvalues = info["eigenvalues"]
    if not eigenvalues:
        step.add(paragraph("diag.eigenvalues.none"))
    else:
        listing = r",\ ".join(trace.ref(ids[lam]) for lam, _ in eigenvalues)
        step.add(paragraph("diag.eigenvalues.one" if len(eigenvalues) == 1 else "diag.eigenvalues.list", count=plain(len(eigenvalues)), list=tex(listing)))
        for lam, m in eigenvalues:
            step.add(paragraph("diag.eigenvalues.line", lam=val(ids[lam]), m=plain(m)))
    if not info["real"] and eigenvalues:
        step.add(paragraph("diag.eigenvalues.missing", found=plain(n - info["missing"]), n=plain(n)))
    return step, ids


def _eigenspace(trace: Trace, phase: str, a_grid: Grid, lam: Expr, lam_id: str, multiplicity: int, first_index: int) -> dict:
    """One eigenspace in the layout of the course. Returns the step, the dimension and the eigenvector columns."""
    rows, n = a_grid.rows, a_grid.n
    label = rf"E_{{{to_latex(lam)}}}(A)"
    step = trace.step("diag.eigenspace", phase)
    step.title = text("diag.step.eigenspace", E=tex(label))
    step.concept("sous-espace-propre", "valeur-propre")
    xs = [Symbol(f"x_{j + 1}") for j in range(n)]
    column = _vector(xs)

    # (a) the definition and the system with λ_0 x_i on the right-hand sides
    step.add(
        paragraph("diag.es.definition", E=tex(label), lam=val(lam_id)),
        math(rf"{label} = \left\{{ X \in \mathbb{{R}}^{{{n}}},\ AX = {''.join(_times(lam))} X \right\}}"),
        matrices(a_grid.item(), column, "=", *_times(lam), column),
        paragraph("diag.es.system"),
    )
    equations = " \\\\ ".join(rf"{_linear(row, xs)} & = & {_linear([lam], [xs[i]])}" for i, row in enumerate(rows))
    step.add(math(rf"\left\{{ \begin{{array}}{{rcl}} {equations} \end{{array}} \right."))

    # (b) the homogeneous system, solved by the Gauss elimination (folded)
    shifted = _lambda_minus(rows, lam)
    ids = [list(row) for row in a_grid.ids]
    for i in range(n):
        ids[i][i] = step.value(shifted[i][i], "coefficient", derivation=rf"{to_latex(rows[i][i])} - {par(lam)} = {to_latex(shifted[i][i])}")
    step.add(
        paragraph("diag.es.homogeneous", lam=val(lam_id)),
        matrices(rf"{_minus_identity(lam, n)} =", Grid(trace, shifted, ids).item()),
        paragraph("diag.es.solve"),
    )
    found = explain_system(trace, _augmented(rows, lam), parent=step, collapsed=True)

    # (c) the principal unknowns with the secondary ones
    principal = list(found["principal"])
    secondary = [j for j in range(n) if j not in principal]
    names = lambda columns: tex(r",\ ".join(to_latex(xs[j]) for j in columns))
    expressions = {c: _tidy(found["expressions"][c]) for c in principal}
    step.add(paragraph("diag.es.unknowns", principal=names(principal), secondary=names(secondary)) if principal else paragraph("diag.es.all_free", secondary=names(secondary)))
    for c in principal:
        expression_id = step.value(expressions[c], "result", derivation=rf"{to_latex(xs[c])} = {to_latex(expressions[c])}")
        step.add(math(rf"{to_latex(xs[c])} = {trace.ref(expression_id)}", [expression_id]))

    # (d) the set, then the free unknowns factored out
    basis = _basis({**found, "expressions": expressions}, n)
    coordinates = [expressions.get(j, xs[j]) for j in range(n)]
    parameters = r",\ ".join(to_latex(xs[j]) for j in secondary)
    combination = " + ".join(rf"{to_latex(xs[s])} {_vector(v)}" for s, v in zip(secondary, basis, strict=True))
    step.add(
        paragraph("diag.es.set"),
        math(rf"{label} = \left\{{ {_vector(coordinates)},\ {parameters} \in \mathbb{{R}} \right\}} = \left\{{ {combination},\ {parameters} \in \mathbb{{R}} \right\}}"),
    )

    # (e) the eigenvectors and the dimension
    grids = [Grid.produced(step, [[e] for e in v], "eigenvector") for v in basis]
    names_v = [f"v_{{{first_index + k + 1}}}" for k in range(len(basis))]
    step.add(paragraph("diag.es.basis", count=plain(len(basis)), E=tex(label)))
    items: list[str | dict] = []
    for k, grid in enumerate(grids):
        items += ([r",\quad "] if k else []) + [f"{names_v[k]} =", grid.item()]
    step.add(matrices(*items))
    for k, v in enumerate(basis):
        if all(e.is_Rational for e in v) and any(e.q != 1 for e in v):
            factor = ilcm(*[e.q for e in v])
            step.add(paragraph("diag.es.multiple", v=tex(names_v[k]), k=plain(factor), w=tex(_vector([factor * e for e in v]))))
    step.add(paragraph("diag.es.dimension", E=tex(label), d=plain(len(basis)), m=plain(multiplicity)))
    step.concept("dimension", "base")

    # (f) a check on one eigenvector
    if basis:
        v, grid = basis[0], grids[0]
        product = _product(step, a_grid, grid)
        right: list[str | dict] = [*_times(lam), grid.item()]
        if lam != 1:  # for 1, lam v is v itself
            scaled = Grid.produced(step, [[_tidy(lam * e)] for e in v], "result", [[rf"{par(lam)} \times {par(e)} = {to_latex(_tidy(lam * e))}"] for e in v])
            right += ["=", scaled.item()]
        step.add(paragraph("diag.es.check", v=tex(names_v[0])), matrices(a_grid.item(), grid.item(), "=", product.item(), "=", *right))
    return {"step": step, "found": found, "basis": basis, "grids": grids, "names": names_v}


def _questions(info: dict, steps: dict, analysis: dict | None) -> list[dict]:
    n = info["n"]
    questions = [{"id": "polynomial", "kind": "diag.polynomial", "stepId": steps["polynomial"].id, "answerType": "expression", "prompt": text("diag.q.polynomial"), "decomposes": False}]
    if info["eigenvalues"]:
        questions.append({
            "id": "eigenvalues", "kind": "diag.eigenvalues", "stepId": steps["eigenvalues"].id, "answerType": "expressions", "prompt": text("diag.q.eigenvalues"),
            "options": [{"id": str(i), "latex": rf"\lambda_{{{i + 1}}}"} for i in range(len(info["eigenvalues"]))], "decomposes": False,
        })
    if analysis is not None:
        lam = info["eigenvalues"][-1][0]
        last = analysis["spaces"][-1]
        questions.append({
            "id": "eigenvector", "kind": "diag.eigenvector", "stepId": last["step"].id, "answerType": "matrix", "prompt": text("diag.q.eigenvector", lam=tex(to_latex(lam)), d=plain(len(last["basis"]))),
            "shape": {"rows": n, "cols": len(last["basis"])}, "decomposes": False,
        })
    questions.append({
        "id": "diagonalisable", "kind": "diag.diagonalisable", "stepId": steps["diagonalisable"].id, "answerType": "choice", "prompt": text("diag.q.diagonalisable"),
        "options": [{"id": "yes", "key": "diag.q.diagonalisable.yes"}, {"id": "no", "key": "diag.q.diagonalisable.no"}], "decomposes": False,
    })
    return questions


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    rows = _parse(input.get("matrix"))
    n = len(rows)
    info = _structure(rows)
    trace = Trace(PAGE, {"matrix": input["matrix"]}, options.get("locale", "fr"))
    a_grid = Grid.from_input(trace, rows, "entry")
    trace.intro = [paragraph("diag.intro", n=plain(n)), matrices("A =", a_grid.item())]
    steps: dict[str, Step] = {}

    # ----- Phase 1: the characteristic polynomial -----
    phase = trace.phase("polynome", "diag.phase.polynomial")
    steps["polynomial"] = _polynomial(trace, phase, a_grid, info)

    # ----- Phase 2: the eigenvalues -----
    phase = trace.phase("valeurs-propres", "diag.phase.eigenvalues")
    steps["eigenvalues"], ids = _eigenvalues(trace, phase, info)
    eigenvalues = info["eigenvalues"]
    summary: dict = {"order": n, "polynomial": srepr(info["poly"]), "real": info["real"]}

    if not info["real"]:
        # A factor without a real root: nothing more can be done in R.
        steps["diagonalisable"] = steps["eigenvalues"]
        trace.conclusion = [result("diag.conclusion.complex", tone="rejected"), callout("remark", "diag.remark.complex")]
        trace.summary = {
            **summary,
            "eigenvalues": [{"value": srepr(lam), "multiplicity": m, "dimension": None, "basis": None} for lam, m in eigenvalues],
            "diagonalisable": False, "D": None, "P": None,
        }
        trace.questions = _questions(info, steps, None)
        return trace.to_dict()

    # ----- Phase 3: one eigenspace per eigenvalue -----
    phase = trace.phase("sous-espaces", "diag.phase.eigenspaces")
    spaces: list[dict] = []
    for lam, m in eigenvalues:
        spaces.append(_eigenspace(trace, phase, a_grid, lam, ids[lam], m, sum(len(s["basis"]) for s in spaces)))
    first_small = next(((lam, m, len(space["basis"])) for (lam, m), space in zip(eigenvalues, spaces, strict=True) if len(space["basis"]) != m), None)
    diagonalisable = first_small is None

    # ----- Phase 4: diagonalisability -----
    phase = trace.phase("diagonalisabilite", "diag.phase.diagonalisable")
    step = trace.step("diag.diagonalisable", phase)
    step.title = text("diag.step.diagonalisable")
    step.concept("matrice-diagonalisable", "multiplicite", "sous-espace-propre")
    steps["diagonalisable"] = step
    step.add(paragraph("diag.diag.theorem"))
    for (lam, m), space in zip(eigenvalues, spaces, strict=True):
        step.add(paragraph("diag.diag.line", lam=val(ids[lam]), m=plain(m), d=plain(len(space["basis"]))))
    total = sum(len(space["basis"]) for space in spaces)
    if diagonalisable:
        step.add(paragraph("diag.diag.yes", total=plain(total), n=plain(n)))
        if len(eigenvalues) == n:
            step.add(paragraph("diag.diag.shortcut.distinct", n=plain(n)))
        if _symmetric(rows):
            step.add(paragraph("diag.diag.shortcut.symmetric"))
    else:
        lam, m, d = first_small
        step.add(paragraph("diag.diag.no", lam=val(ids[lam]), m=plain(m), d=plain(d)))

    summary_values = [
        {"value": srepr(lam), "multiplicity": m, "dimension": len(space["basis"]), "basis": [[srepr(e) for e in v] for v in space["basis"]]}
        for (lam, m), space in zip(eigenvalues, spaces, strict=True)
    ]
    if not diagonalisable:
        lam, m, d = first_small
        trace.conclusion = [result("diag.conclusion.small", tone="rejected", lam=val(ids[lam]), m=plain(m), d=plain(d))]
        trace.summary = {**summary, "eigenvalues": summary_values, "diagonalisable": False, "D": None, "P": None}
        trace.questions = _questions(info, steps, {"spaces": spaces})
        return trace.to_dict()

    # ----- Phase 5: D, P, the checks and the powers -----
    phase = trace.phase("matrices", "diag.phase.matrices")
    diagonal = _diagonal(info)
    d_ids = [ids[lam] for lam, m in eigenvalues for _ in range(m)]
    d_rows = [[diagonal[i] if i == j else Integer(0) for j in range(n)] for i in range(n)]
    d_grid = Grid(trace, d_rows, [[d_ids[i] if i == j else None for j in range(n)] for i in range(n)])
    columns = [(v, g) for space in spaces for v, g in zip(space["basis"], space["grids"], strict=True)]
    p_rows = [[columns[j][0][i] for j in range(n)] for i in range(n)]
    p_grid = Grid(trace, p_rows, [[columns[j][1].ids[i][0] for j in range(n)] for i in range(n)])
    p_matrix = Matrix(p_rows)

    dp = trace.step("diag.dp", phase)
    dp.title = text("diag.step.dp")
    dp.concept("matrice-diagonale", "matrice-de-passage", "valeur-propre", "vecteur-propre")
    dp.add(
        paragraph("diag.dp.intro"),
        matrices("D =", d_grid.item(), r"\qquad P =", p_grid.item()),
        paragraph("diag.dp.order"),
        math(r"D = P^{-1} A P"),
    )

    verify = trace.step("diag.verify", phase)
    verify.title = text("diag.step.verify")
    verify.concept("matrice-inversible", "produit-matriciel")
    ap, pd = _product(verify, a_grid, p_grid), _product(verify, p_grid, d_grid)
    verify.add(paragraph("diag.verify.intro"), matrices("AP =", ap.item(), r"\qquad PD =", pd.item()), paragraph("diag.verify.equal"))

    powers = trace.step("diag.powers", phase)
    powers.title = text("diag.step.powers")
    powers.concept("matrice-inversible", "produit-matriciel")
    inverse = p_matrix.inv().applyfunc(_tidy)
    inverse_grid = Grid.produced(powers, [list(inverse.row(i)) for i in range(n)], "coefficient")
    d_power = [[diagonal[i] ** POWER if i == j else Integer(0) for j in range(n)] for i in range(n)]
    power = (p_matrix * Matrix(d_power) * inverse).applyfunc(lambda e: simplify(expand(e)))
    powers.data = {"power": [[srepr(c) for c in power.row(i)] for i in range(n)]}  # A^n as exact expressions in the symbol n
    powers.add(
        paragraph("diag.powers.relation"),
        math(r"A = P D P^{-1}"),
        math(r"A^{n} = P D^{n} P^{-1}"),
        paragraph("diag.powers.telescope"),
        math(rf"D^{{n}} = {matrix_latex(d_power)}"),
        paragraph("diag.powers.inverse"),
        matrices("P^{-1} =", inverse_grid.item()),
        paragraph("diag.powers.result"),
        math(rf"A^{{n}} = P D^{{n}} P^{{-1}} = {matrix_latex([list(power.row(i)) for i in range(n)])}"),
    )

    trace.conclusion = [
        result("diag.conclusion", D=tex(matrix_latex(d_rows)), P=tex(matrix_latex(p_rows))),
        callout("remark", "diag.remark"),
    ]
    trace.summary = {
        **summary,
        "eigenvalues": summary_values,
        "diagonalisable": True,
        "D": [[srepr(c) for c in row] for row in d_rows],
        "P": [[srepr(c) for c in row] for row in p_rows],
    }
    questions = _questions(info, steps, {"spaces": spaces})
    questions.append({
        "id": "p", "kind": "diag.p", "stepId": dp.id, "answerType": "matrix", "prompt": text("diag.q.p", D=tex(matrix_latex(d_rows))),
        "shape": {"rows": n, "cols": n}, "decomposes": False,
    })
    trace.questions = questions
    return trace.to_dict()


# ---------------------------------------------------------------------------
# Practice: checking an answer
# ---------------------------------------------------------------------------

def _verdict(value: str, note: str | None = None, **params: str) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = params
    return out


def _incorrect(note: str, wrong: list[str] | None = None, **params: str) -> dict:
    out = _verdict("incorrect", note, **params)
    if wrong is not None:
        out["wrong"] = wrong
    return out


def _same(first: Expr, second: Expr) -> bool:
    return _is_zero(first - second)


def _numeric_matrix(value: object, rows: int, cols: int) -> list[list[Expr]]:
    """A matrix typed by the student: the shape asked, numbers only."""
    parsed = parse_matrix(value, max_rows=MAX_ORDER, max_cols=MAX_ORDER)
    if len(parsed) != rows or len(parsed[0]) != cols:
        raise InvalidInput("diag.check.shape", field="matrix")
    for i, row in enumerate(parsed):
        for j, c in enumerate(row):
            if c.free_symbols:
                raise InvalidInput("diag.check.not_numeric", field=f"matrix.{i}.{j}")
    return parsed


def _is_eigenvector(a: Matrix, lam: Expr, v: Matrix) -> bool:
    return any(not _is_zero(e) for e in v) and all(_is_zero(e) for e in a * v - lam * v)


def _rank(columns: Matrix) -> int:
    return columns.rank(simplify=True)


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (accepted, with a note), or `incorrect`."""
    rows = _parse(context.get("matrix"))
    n = len(rows)
    a = Matrix(rows)
    info = _structure(rows)
    eigenvalues = info["eigenvalues"]

    if kind == "diag.polynomial":
        given = parse_expression(_SPELLED_LAMBDA.sub("l", str(answer.get("value", ""))), names=NAMES, field="value")
        if _same(given, info["poly"]):
            return _verdict("correct")
        if _same(given, -info["poly"]):
            if n % 2:
                return _verdict("valid-alternative", "diag.check.polynomial_convention")
            return _incorrect("diag.check.polynomial_sign", ["value"])
        return _incorrect("diag.check.polynomial", ["value"])

    if kind == "diag.eigenvalues":
        if not eigenvalues:
            raise InvalidInput("diag.check.no_eigenvalue", field="kind")
        typed = answer.get("values", {}) or {}
        given: list[Expr | None] = []
        for i in range(len(eigenvalues)):
            try:
                given.append(parse_expression(str(typed.get(str(i), "")), names={}, field=f"values.{i}"))
            except InvalidInput:
                given.append(None)
        expected = [lam for lam, _ in eigenvalues]
        if all(g is not None and _same(g, e) for g, e in zip(given, expected, strict=True)):
            return _verdict("correct")
        taken: set[int] = set()
        wrong = []
        for i, g in enumerate(given):
            match = next((k for k, e in enumerate(expected) if k not in taken and g is not None and _same(g, e)), None)
            if match is None:
                wrong.append(str(i))
            else:
                taken.add(match)
        if not wrong:
            return _verdict("valid-alternative", "diag.check.eigenvalues_order")
        opposite = all(given[int(i)] is not None and any(_same(-given[int(i)], e) for e in expected) for i in wrong)
        return _incorrect("diag.check.eigenvalues_sign" if opposite else "diag.check.eigenvalues", wrong)

    needs_real = kind in ("diag.eigenvector", "diag.p")
    if kind not in ("diag.eigenvector", "diag.diagonalisable", "diag.p"):
        raise InvalidInput("diag.check.unknown", field="kind")
    if needs_real and not info["real"]:
        raise InvalidInput("diag.check.not_real", field="kind")
    bases = _bases(rows, info) if info["real"] else []

    if kind == "diag.diagonalisable":
        choice = str(answer.get("choice", ""))
        if choice not in ("yes", "no"):
            raise InvalidInput("diag.check.no_choice", field="choice")
        diagonalisable = _diagonalisable(info, bases)
        if (choice == "yes") == diagonalisable:
            return _verdict("correct")
        if choice == "no":
            return _incorrect("diag.check.diag_is", [choice])
        if not info["real"]:
            return _incorrect("diag.check.diag_complex", [choice])
        (lam, m), basis = next(((e, b) for e, b in zip(eigenvalues, bases, strict=True) if len(b) != e[1]))
        return _incorrect("diag.check.diag_small", [choice], lam=to_latex(lam), m=str(m), d=str(len(basis)))

    if kind == "diag.eigenvector":
        lam, _ = eigenvalues[-1]
        reference = bases[-1]
        d = len(reference)
        student = _numeric_matrix(answer.get("matrix"), n, d)
        columns = [Matrix([student[i][j] for i in range(n)]) for j in range(d)]
        for j, v in enumerate(columns):
            if all(_is_zero(e) for e in v):
                return _incorrect("diag.check.eigenvector_zero", col=str(j + 1))
            if not _is_eigenvector(a, lam, v):
                other = next((mu for mu, _ in eigenvalues[:-1] if _is_eigenvector(a, mu, v)), None)
                if other is not None:
                    return _incorrect("diag.check.eigenvector_other", lam=to_latex(lam), mu=to_latex(other), col=str(j + 1))
                return _incorrect("diag.check.eigenvector", lam=to_latex(lam), col=str(j + 1))
        if _rank(Matrix.hstack(*columns)) != d:
            return _incorrect("diag.check.eigenvector_dependent", d=str(d))
        if Matrix(student) == Matrix.hstack(*[Matrix(v) for v in reference]):
            return _verdict("correct")
        return _verdict("valid-alternative", "diag.check.eigenvector_alternative")

    # diag.p
    if not _diagonalisable(info, bases):
        raise InvalidInput("diag.check.not_diagonalisable", field="kind")
    d_matrix = Matrix([[lam if i == j else 0 for j in range(n)] for i, lam in enumerate(_diagonal(info))])
    student = Matrix(_numeric_matrix(answer.get("matrix"), n, n))
    columns = [student[:, j] for j in range(n)]
    if all(_same(e, 0) for e in (a * student - student * d_matrix)) and not _is_zero(student.det(method="berkowitz")):
        return _verdict("correct")
    eigen_columns = [any(_is_eigenvector(a, lam, v) for lam, _ in eigenvalues) for v in columns]
    if all(eigen_columns):
        if _is_zero(student.det(method="berkowitz")):
            return _incorrect("diag.check.p_singular")
        return _incorrect("diag.check.p_order")
    bad = eigen_columns.index(False)
    return _incorrect("diag.check.p_columns", col=str(bad + 1))


# ---------------------------------------------------------------------------
# Practice: new exercises
# ---------------------------------------------------------------------------

def _unimodular(rng: random.Random, n: int) -> Matrix:
    """A small integer matrix of determinant 1 or -1, so that its inverse is an integer matrix too."""
    while True:
        p = eye(n)
        for _ in range(rng.randint(2, 4)):
            i, j = rng.sample(range(n), 2)
            if rng.randrange(4) == 0:
                p.row_swap(i, j)
            else:
                p[i, :] = p[i, :] + rng.choice([-2, -1, 1, 2]) * p[j, :]
        if p != eye(n) and max(abs(e) for e in p) <= 3:
            return p


def _conjugate(rng: random.Random, core: Matrix) -> Matrix | None:
    n = core.rows
    p = _unimodular(rng, n)
    a = p * core * p.inv()
    if a.is_diagonal() or max(abs(e) for e in a) > 14:
        return None
    return a


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """An exercise to finish by hand: A = P D P^-1 with a small integer P of determinant ±1, so every step stays integer."""
    rng = random.Random(seed)
    while True:
        if level <= 1:
            first, second = rng.sample(range(-4, 6), 2)
            core = Matrix([[first, 0], [0, second]])
        elif level == 2:
            if rng.randrange(4) == 0:  # a Jordan block: one eigenvalue, one eigenvector
                a = rng.randint(-3, 4)
                core = Matrix([[a, 1], [0, a]])
            else:
                core = Matrix.diag(*rng.sample(range(-3, 5), 3))
        else:
            a, b = rng.sample(range(-3, 4), 2)
            if rng.randrange(2):
                core = Matrix([[a, 1, 0], [0, a, 0], [0, 0, b]])  # not diagonalisable
            else:
                diagonal = [a, a, b]
                rng.shuffle(diagonal)
                core = Matrix.diag(*diagonal)
        matrix = _conjugate(rng, core)
        if matrix is not None:
            return {"matrix": [[str(e) for e in matrix.row(i)] for i in range(matrix.rows)]}


"""Linear maps given by their matrix (SPEC §12.1, a bonus chapter; digest chapter 5).

A map `f : R^n -> R^p` is given by its matrix `A` (p rows, n columns) in the canonical bases, and a task:

- `image-vecteur`: the image `f(u) = A u` of a vector, the product explained row by column;
- `noyau-image`: the kernel (a homogeneous system, solved by the shared Gauss elimination), the image
  (spanned by the columns of A, a free family extracted from the principal columns), the rank theorem
  and the injective / surjective / bijective questions;
- `changement-base`: for an endomorphism, the matrix `A' = P^-1 A P` in the basis given by the columns of `P`.

The solver returns data only; every sentence is a key of the French locale.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Expr, Integer, Matrix, Symbol, cancel, diff, expand, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import determinant as det_method
from ...parsing import parse_entry, parse_number
from ...printing import to_latex
from ...trace.matrices import Grid, matrices, matrix_latex, par, parse_matrix
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val
from .pivot_gauss import explain_system

PAGE = "applications-lineaires"
TASKS = ("image-vecteur", "noyau-image", "changement-base")
MAX_SIZE = 4
MAX_BASIS = 3
UNKNOWN_NAMES = "xyzt"
NATURES = ("injective", "surjective", "bijective")
TIMES = r" \times "


# ---------------------------------------------------------------------------
# Reading the input
# ---------------------------------------------------------------------------

@dataclass
class Problem:
    task: str
    rows: list[list[Expr]]
    vector: list[Expr] | None
    basis: list[list[Expr]] | None

    @property
    def p(self) -> int:
        return len(self.rows)

    @property
    def n(self) -> int:
        return len(self.rows[0])


def _numeric(entries: list[list[Expr]], field: str) -> None:
    for i, row in enumerate(entries):
        for j, entry in enumerate(row):
            if not entry.is_Rational:
                raise InvalidInput("applin.error.not_numeric", field=f"{field}.{i}.{j}")


def _read_vector(value: object, n: int) -> list[Expr]:
    """A vector typed as a flat list, or as a one-column matrix."""
    if not isinstance(value, list):
        raise InvalidInput("applin.error.vector", field="vector")
    cells = [cell[0] if isinstance(cell, list) and len(cell) == 1 else cell for cell in value]
    if len(cells) != n or any(isinstance(cell, (list, dict)) for cell in cells):
        raise InvalidInput("applin.error.vector_size", field="vector")
    entries = [parse_entry(str(cell), field=f"vector.{i}.0") for i, cell in enumerate(cells)]
    for i, entry in enumerate(entries):
        if not entry.is_Rational:
            raise InvalidInput("applin.error.not_numeric", field=f"vector.{i}.0")
    return entries


def _read(input: dict) -> Problem:
    task = input.get("task")
    if task not in TASKS:
        raise InvalidInput("applin.error.task", field="task")
    rows = parse_matrix(input.get("matrix"), "matrix", max_rows=MAX_SIZE, max_cols=MAX_SIZE)
    _numeric(rows, "matrix")
    problem = Problem(task, rows, None, None)
    if task == "image-vecteur":
        problem.vector = _read_vector(input.get("vector"), problem.n)
    elif task == "changement-base":
        if problem.n != problem.p:
            raise InvalidInput("applin.error.not_endomorphism", field="matrix")
        if problem.n > MAX_BASIS:
            raise InvalidInput("applin.error.endomorphism_size", field="matrix")
        if problem.n < 2:
            raise InvalidInput("applin.error.endomorphism_size", field="matrix")
        basis = parse_matrix(input.get("basis"), "basis", max_rows=MAX_BASIS, max_cols=MAX_BASIS, square=True)
        _numeric(basis, "basis")
        if len(basis) != problem.n:
            raise InvalidInput("applin.error.basis_size", field="basis")
        problem.basis = basis
    return problem


def _echo(problem: Problem, input: dict) -> dict:
    """The input as the trace gives it back: only what the task uses."""
    out: dict = {"matrix": input["matrix"], "task": problem.task}
    if problem.vector is not None:
        out["vector"] = input["vector"]
    if problem.basis is not None:
        out["basis"] = input["basis"]
    return out


# ---------------------------------------------------------------------------
# Exact reference values
# ---------------------------------------------------------------------------

def _kernel_basis(rows: list[list[Expr]]) -> list[list[Expr]]:
    """SymPy's basis of the kernel, as a list of vectors."""
    return [list(vector) for vector in Matrix(rows).nullspace()]


def _rank(rows: list[list[Expr]]) -> int:
    return Matrix(rows).rank()


def _srepr_vectors(vectors: list[list[Expr]]) -> list[list[str]]:
    return [[srepr(c) for c in vector] for vector in vectors]


def _same(first: Matrix, second: Matrix) -> bool:
    return first.shape == second.shape and all(expand(x - y) == 0 for x, y in zip(first, second, strict=True))


def _rows_of(matrix: Matrix) -> list[list[Expr]]:
    return [[matrix[i, j] for j in range(matrix.cols)] for i in range(matrix.rows)]


# ---------------------------------------------------------------------------
# Shared pieces of the explanation
# ---------------------------------------------------------------------------

def _space(k: int) -> dict:
    return tex(rf"\mathbb{{R}}^{{{k}}}")


def _column(grid: Grid, j: int) -> Grid:
    """Column j of a grid, as a grid that keeps the ids of its entries."""
    return Grid(grid.trace, [[row[j]] for row in grid.rows], [[ids[j]] for ids in grid.ids])


def _column_refs(grid: Grid, j: int) -> str:
    """Column j of a grid as LaTeX whose entries can be clicked."""
    return r"\begin{pmatrix} " + r" \\ ".join(grid.ref(i, j) for i in range(grid.n)) + r" \end{pmatrix}"


def _column_latex(entries: list[Expr]) -> str:
    return matrix_latex([[entry] for entry in entries])


def _names(symbols: list[Symbol]) -> dict:
    return tex(r",\ ".join(to_latex(s) for s in symbols))


def _list(numbers: list[int]) -> dict:
    return tex(r",\ ".join(str(k) for k in numbers))


def _multiply(trace: Trace, step: Step, left: Grid, right: Grid, lname: str, rname: str, open_first: bool) -> Grid:
    """A product `left x right`, with one titled child step per entry ("ligne par colonne").

    A product by a column gives coordinates `y_i`; any other product gives coefficients `c_{i,j}`.
    """
    n, q, p = left.n, left.p, right.p
    kind = "coordinate" if p == 1 else "coefficient"
    values = [[expand(sum((left.rows[i][k] * right.rows[k][j] for k in range(q)), Integer(0))) for j in range(p)] for i in range(n)]
    children: dict[tuple[int, int], Step] = {}
    ids: list[list[str]] = []
    for i in range(n):
        ids.append([])
        for j in range(p):
            child = step.child(f"applin.{kind}")
            child.collapsed = not (open_first and (i, j) == (0, 0))
            name = rf"y_{{{i + 1}}}" if p == 1 else rf"c_{{{i + 1},{j + 1}}}"
            line = " + ".join(rf"{par(left.rows[i][k])}{TIMES}{par(right.rows[k][j])}" for k in range(q))
            vid = child.value(values[i][j], "entry", derivation=rf"{name} = {line} = {to_latex(values[i][j])}")
            child.title = text(f"applin.{kind}.title", row=plain(i + 1), col=plain(j + 1), value=val(vid))
            children[(i, j)] = child
            ids[i].append(vid)
    out = Grid(trace, values, ids)
    step.add(matrices(left.item(), TIMES.strip(), right.item(), "=", out.item()))
    for (i, j), child in children.items():
        name = rf"y_{{{i + 1}}}" if p == 1 else rf"c_{{{i + 1},{j + 1}}}"
        terms = [f"{left.ref(i, k, True)}{TIMES}{right.ref(k, j, True)}" for k in range(q)]
        refs = [x for k in range(q) for x in (left.ids[i][k], right.ids[k][j])]
        child.add(
            paragraph(f"applin.{kind}.how", row=plain(i + 1), col=plain(j + 1), lname=tex(lname), rname=tex(rname)),
            matrices(
                left.item(highlight={"rows": [{"row": i, "role": "target"}]}),
                TIMES.strip(),
                right.item(highlight={"cols": [{"col": j, "role": "target"}]}),
                "=",
                out.item(highlight={"cells": [{"row": i, "col": j, "role": "result"}]}),
            ),
            math(rf"{name} = {' + '.join(terms)} = {trace.ref(ids[i][j])}", [*dict.fromkeys(refs), ids[i][j]]),
        )
    return out


def _intro(trace: Trace, problem: Problem, a: Grid, other: tuple[str, Grid] | None) -> None:
    """`other` is the second datum of the task (u or P): practice shows the intro's displays as its statement."""
    n, p = problem.n, problem.p
    data: list[str | dict] = ["A =", a.item()]
    if other:
        data += [rf"\qquad {other[0]} =", other[1].item()]
    trace.intro = [
        paragraph(f"applin.intro.{problem.task}"),
        matrices(*data),
        paragraph("applin.intro.size", n=plain(n), p=plain(p), source=_space(n), target=_space(p)),
    ]


def _summary(problem: Problem, **found: object) -> dict:
    base: dict = {
        "n": problem.n, "p": problem.p, "task": problem.task, "rank": None, "kernel_dimension": None, "kernel_basis": None,
        "image_basis": None, "injective": None, "surjective": None, "bijective": None, "image": None, "new_matrix": None,
    }
    return {**base, **found}


# ---------------------------------------------------------------------------
# The solver
# ---------------------------------------------------------------------------

@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _read(input)
    trace = Trace(PAGE, _echo(problem, input), options.get("locale", "fr"))
    a = Grid.from_input(trace, problem.rows, "entry")
    if problem.task == "image-vecteur":
        assert problem.vector is not None
        u = Grid.from_input(trace, [[c] for c in problem.vector], "entry")
        _intro(trace, problem, a, ("u", u))
        _image_of_vector(trace, problem, a, u)
    elif problem.task == "noyau-image":
        _intro(trace, problem, a, None)
        _study(trace, problem, a)
    else:
        assert problem.basis is not None
        p_grid = Grid.from_input(trace, problem.basis, "entry")
        _intro(trace, problem, a, ("P", p_grid))
        _change_of_basis(trace, problem, a, p_grid)
    return trace.to_dict()


# ----- Task 1: the image of a vector ----------------------------------------

def _image_of_vector(trace: Trace, problem: Problem, a: Grid, u: Grid) -> None:
    phase = trace.phase("image", "applin.phase.image_vector")
    step = trace.step("applin.image_vector", phase)
    step.title = text("applin.step.image_vector")
    step.concept("application-lineaire", "produit-matriciel")
    step.add(paragraph("applin.image_vector.how"), paragraph("applin.image_vector.product"))
    out = _multiply(trace, step, a, u, "A", "u", open_first=True)
    image = [row[0] for row in out.rows]
    trace.conclusion = [result("applin.conclusion.image_vector", expr=tex(r"f(u) = " + _column_latex(image)))]
    trace.summary = _summary(problem, image=[srepr(c) for c in image])
    trace.questions = [{
        "id": "image", "kind": "applin.image_vector", "stepId": step.id, "answerType": "matrix", "prompt": text("applin.q.image_vector"),
        "shape": {"rows": problem.p, "cols": 1}, "decomposes": False,
    }]


# ----- Task 2: kernel, image, rank theorem, nature ------------------------

def _study(trace: Trace, problem: Problem, a: Grid) -> None:
    n, p = problem.n, problem.p
    unknowns = [Symbol(name) for name in UNKNOWN_NAMES[:n]]

    # ----- Phase 1: the kernel -----
    phase = trace.phase("noyau", "applin.phase.noyau")
    kernel = trace.step("applin.kernel", phase)
    kernel.title = text("applin.step.kernel")
    kernel.concept("noyau", "application-lineaire", "systeme-lineaire", "base", "dimension")
    zeros = _column_latex([Integer(0)] * p)
    kernel.add(
        paragraph("applin.kernel.definition"),
        matrices(a.item(), _column_latex(unknowns), "=", zeros),
        paragraph("applin.kernel.system"),
    )
    found = explain_system(trace, [[*row, Integer(0)] for row in a.rows], parent=kernel, unknowns=unknowns, collapsed=True)
    principal: list[int] = list(found["principal"])
    secondary = [j for j in range(n) if j not in principal]
    expressions: dict[int, Expr] = found["expressions"]
    rank = len(principal)
    dim = len(secondary)
    coordinates = [expressions[j] if j in principal else unknowns[j] for j in range(n)]
    vectors = [[diff(coordinates[j], unknowns[s]) if j in principal else Integer(1 if j == s else 0) for j in range(n)] for s in secondary]

    kernel.add(paragraph("applin.kernel.elimination", count=plain(rank)) if rank else paragraph("applin.kernel.elimination.none"))
    dim_id = kernel.value(Integer(dim), "dimension", derivation=rf"\dim \ker(f) = {dim}")
    kernel_basis: Grid | None = None
    if dim == 0:
        kernel.add(paragraph("applin.kernel.trivial"), math(r"\ker(f) = \{0\}"), paragraph("applin.kernel.dimension.zero", dim=val(dim_id)))
    else:
        if principal:
            kernel.add(paragraph("applin.kernel.express", principal=_names([unknowns[j] for j in principal]), secondary=_names([unknowns[j] for j in secondary])))
            kernel.add(*[math(rf"{to_latex(unknowns[j])} = {to_latex(expressions[j])}") for j in principal])
        else:
            kernel.add(paragraph("applin.kernel.all_free", secondary=_names([unknowns[j] for j in secondary])))
        sec_symbols = [unknowns[s] for s in secondary]
        derivations = [
            [
                rf"{to_latex(unknowns[j])} = {to_latex(coordinates[j])}, \quad "
                + r",\ ".join(rf"{to_latex(unknowns[t])} = {1 if t == s else 0}" for t in secondary)
                + rf" \;\Longrightarrow\; {to_latex(unknowns[j])} = {to_latex(vectors[k][j])}"
                for k, s in enumerate(secondary)
            ]
            for j in range(n)
        ]
        kernel_basis = Grid.produced(kernel, [[vectors[k][j] for k in range(dim)] for j in range(n)], "vector", derivations)
        parameters = rf"{_names(sec_symbols)['latex']} \in \mathbb{{R}}"
        factored = " + ".join(rf"{to_latex(unknowns[s])} {_column_refs(kernel_basis, k)}" for k, s in enumerate(secondary))
        spanned = ",\\ ".join(_column_refs(kernel_basis, k) for k in range(dim))
        kernel.add(
            paragraph("applin.kernel.chain"),
            math(rf"\ker(f) = \left\{{ {_column_latex(coordinates)} \;\middle|\; {parameters} \right\}}"),
            math(rf"\ker(f) = \left\{{ {factored} \;\middle|\; {parameters} \right\}}"),
            math(rf"\ker(f) = \mathrm{{Vect}}\left( {spanned} \right)"),
            paragraph("applin.kernel.basis", count=plain(dim), dim=val(dim_id)),
        )
        kernel.add(paragraph("applin.kernel.basis.why", count=plain(dim)))
    kernel_step = kernel

    # ----- Phase 2: the image -----
    phase = trace.phase("image", "applin.phase.image")
    image = trace.step("applin.image", phase)
    image.title = text("applin.step.image")
    image.concept("image-application", "sous-espace-engendre", "famille-generatrice", "famille-libre", "base", "rang", "combinaison-lineaire")
    generators = [f"f(e_{{{j + 1}}})" for j in range(n)]
    image.add(
        paragraph("applin.image.definition"),
        math(r"\mathrm{Im}(f) = \mathrm{Vect}\left(" + ", ".join(generators) + r"\right)"),
        paragraph("applin.image.columns"),
    )
    image.add(matrices(*[piece for j in range(n) for piece in ([r",\quad"] if j else []) + [f"{generators[j]} =", _column(a, j).item()]]))
    rank_id = image.value(Integer(rank), "rank", derivation=rf"\mathrm{{rg}}(f) = {rank}")
    image_basis: list[list[Expr]] = [[row[j] for row in a.rows] for j in principal]
    if rank == 0:
        image.add(paragraph("applin.image.zero"), math(r"\mathrm{Im}(f) = \{0\}"), paragraph("applin.image.rank.zero", rank=val(rank_id)))
    else:
        marked = a.item(highlight={"cols": [{"col": j, "role": "pivot"} for j in principal]})
        spanned_image = r"\mathrm{Im}(f) = \mathrm{Vect}\left( " + ",\\ ".join(_column_refs(a, j) for j in principal) + r" \right)"
        image.add(
            paragraph("applin.image.extract", count=plain(rank), columns=_list([j + 1 for j in principal])),
            matrices("A =", marked),
            paragraph("applin.image.why"),
            math(spanned_image),
            paragraph("applin.image.rank", rank=val(rank_id), count=plain(rank)),
        )
    image_step = image

    # ----- Phase 3: rank theorem, injective / surjective / bijective -----
    phase = trace.phase("bilan", "applin.phase.bilan")
    theorem = trace.step("applin.rank_theorem", phase)
    theorem.title = text("applin.step.rank_theorem")
    theorem.concept("theoreme-du-rang", "rang", "dimension")
    theorem.add(
        paragraph("applin.theorem.intro"),
        math(rf"\dim \ker(f) + \mathrm{{rg}}(f) = {trace.ref(dim_id)} + {trace.ref(rank_id)} = {n}", [dim_id, rank_id]),
        paragraph("applin.theorem.check", n=plain(n)),
    )
    injective, surjective = dim == 0, rank == p
    bijective = injective and surjective
    nature = trace.step("applin.nature", phase)
    nature.title = text("applin.step.nature")
    nature.concept("injective", "surjective", "bijective")
    reason = "both" if not injective and not surjective else "injective" if not injective else "surjective"
    nature.add(
        paragraph(f"applin.nature.injective.{'yes' if injective else 'no'}", dim=val(dim_id)),
        paragraph(f"applin.nature.surjective.{'yes' if surjective else 'no'}", rank=val(rank_id), p=plain(p)),
        paragraph("applin.nature.bijective.yes" if bijective else f"applin.nature.bijective.no_{reason}"),
    )
    if n != p:
        nature.add(callout("remark", "applin.nature.size", n=plain(n), p=plain(p)))

    # ----- Conclusion -----
    kernel_latex = r"\{0\}" if dim == 0 else r"\mathrm{Vect}\left(" + ", ".join(_column_latex(v) for v in vectors) + r"\right)"
    image_latex = r"\{0\}" if rank == 0 else r"\mathrm{Vect}\left(" + ", ".join(_column_latex(v) for v in image_basis) + r"\right)"
    trace.conclusion = [
        result("applin.conclusion.kernel", kernel=tex(rf"\ker(f) = {kernel_latex}"), dim=plain(dim)),
        result("applin.conclusion.image", image=tex(rf"\mathrm{{Im}}(f) = {image_latex}"), rank=plain(rank)),
        paragraph(f"applin.conclusion.injective.{'yes' if injective else 'no'}"),
        paragraph(f"applin.conclusion.surjective.{'yes' if surjective else 'no'}"),
    ]
    if bijective:
        trace.conclusion.append(callout("remark", "applin.conclusion.bijective"))
    else:
        trace.conclusion.append(callout("remark", f"applin.conclusion.not_bijective.{reason}"))
    trace.summary = _summary(
        problem,
        rank=rank, kernel_dimension=dim, kernel_basis=_srepr_vectors(vectors), image_basis=_srepr_vectors(image_basis),
        injective=injective, surjective=surjective, bijective=bijective,
    )
    questions = [{
        "id": "kernel_dimension", "kind": "applin.kernel_dimension", "stepId": kernel_step.id, "answerType": "number",
        "prompt": text("applin.q.kernel_dimension"), "decomposes": False,
    }]
    if dim > 0:
        questions.append({
            "id": "kernel_basis", "kind": "applin.kernel_basis", "stepId": kernel_step.id, "answerType": "matrix", "prompt": text("applin.q.kernel_basis"),
            "shape": {"rows": n, "cols": dim}, "decomposes": False,
        })
    questions.append({"id": "rank", "kind": "applin.rank", "stepId": image_step.id, "answerType": "number", "prompt": text("applin.q.rank"), "decomposes": False})
    questions.append({
        "id": "nature", "kind": "applin.nature", "stepId": nature.id, "answerType": "choices", "prompt": text("applin.q.nature"),
        "options": [{"id": option, "key": f"applin.q.nature.{option}"} for option in NATURES], "decomposes": False,
    })
    trace.questions = questions


# ----- Task 3: the matrix in another basis ------------------------------------

def _change_of_basis(trace: Trace, problem: Problem, a: Grid, p_grid: Grid) -> None:
    assert problem.basis is not None
    n = problem.n
    p_rows = problem.basis
    total = expand(Matrix(p_rows).det(method="berkowitz"))

    # ----- Phase 1: do the columns form a basis? -----
    phase = trace.phase("base", "applin.phase.base")
    check = trace.step("applin.basis", phase)
    check.title = text("applin.step.basis")
    check.concept("matrice-de-passage", "base", "determinant", "famille-libre")
    check.add(paragraph("applin.basis.intro", n=plain(n)))
    det_id = det_method.explain(check, p_grid, r"\det(P)")
    if total == 0:
        check.add(paragraph("applin.basis.dependent", det=val(det_id)))
        trace.conclusion = [result("applin.conclusion.not_a_basis", tone="rejected", det=val(det_id)), callout("remark", "applin.conclusion.not_a_basis.remark")]
        trace.summary = _summary(problem)
        trace.questions = []
        return
    check.add(paragraph("applin.basis.ok", det=val(det_id), n=plain(n)))

    # ----- Phase 2: the inverse of P -----
    phase = trace.phase("inverse", "applin.phase.inverse")
    step = trace.step("applin.inverse", phase)
    step.title = text("applin.step.inverse")
    step.concept("matrice-inversible", "comatrice", "determinant")
    adjugate = Matrix(p_rows).adjugate()
    inverse_rows = [[cancel(adjugate[i, j] / total) for j in range(n)] for i in range(n)]
    derivations = [[rf"\frac{{1}}{{{to_latex(total)}}}{TIMES}{par(adjugate[i, j])} = {to_latex(inverse_rows[i][j])}" for j in range(n)] for i in range(n)]
    inverse = Grid.produced(step, inverse_rows, "inverse", derivations)
    step.add(
        paragraph("applin.inverse.how"),
        math(r"P^{-1} = \frac{1}{\det(P)}\,{}^t\mathrm{com}(P)"),
        matrices(rf"P^{{-1}} = \frac{{1}}{{{trace.ref(det_id)}}}", matrix_latex(_rows_of(adjugate)), "=", inverse.item()),
        paragraph("applin.inverse.detail"),
    )

    verify = trace.step("applin.inverse_check", phase)
    verify.title = text("applin.step.inverse_check")
    verify.concept("produit-matriciel", "matrice-identite")
    product = Matrix(p_rows) * Matrix(inverse_rows)
    product_rows = [[cancel(product[i, j]) for j in range(n)] for i in range(n)]
    checks = [
        [rf"{' + '.join(rf'{par(p_rows[i][k])}{TIMES}{par(inverse_rows[k][j])}' for k in range(n))} = {to_latex(product_rows[i][j])}" for j in range(n)]
        for i in range(n)
    ]
    shown = Grid.produced(verify, product_rows, "check", checks)
    verify.add(
        paragraph("applin.inverse_check.intro"),
        matrices(r"P P^{-1} =", p_grid.item(), TIMES.strip(), inverse.item(), "=", shown.item(), rf"= I_{{{n}}}"),
        paragraph("applin.inverse_check.ok"),
    )

    # ----- Phase 3: A' = P^-1 A P, in two products -----
    phase = trace.phase("nouvelle-matrice", "applin.phase.new_matrix")
    first = trace.step("applin.product_ap", phase)
    first.title = text("applin.step.product_ap")
    first.concept("produit-matriciel", "matrice-de-passage")
    first.add(paragraph("applin.new_matrix.formula"), math(r"A' = P^{-1} A P"), paragraph("applin.product_ap.how"))
    ap = _multiply(trace, first, a, p_grid, "A", "P", open_first=False)
    second = trace.step("applin.product_pap", phase)
    second.title = text("applin.step.product_pap")
    second.concept("produit-matriciel", "matrice-de-passage")
    second.add(paragraph("applin.product_pap.how"))
    new = _multiply(trace, second, inverse, ap, r"P^{-1}", "(AP)", open_first=False)
    second.add(callout("warning", "applin.new_matrix.order"))

    trace.conclusion = [result("applin.conclusion.new_matrix", expr=tex(r"A' = P^{-1} A P = " + matrix_latex(new.rows)))]
    trace.summary = _summary(problem, new_matrix=[[srepr(c) for c in row] for row in new.rows])
    trace.questions = [{
        "id": "new_matrix", "kind": "applin.new_matrix", "stepId": second.id, "answerType": "matrix", "prompt": text("applin.q.new_matrix"),
        "shape": {"rows": n, "cols": n}, "decomposes": False,
    }]


# ---------------------------------------------------------------------------
# Practice: checking an answer
# ---------------------------------------------------------------------------

def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None, **params: str) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = params
    if wrong is not None:
        out["wrong"] = wrong
    return out


def _incorrect(note: str, wrong: list[str] | None = None, **params: str) -> dict:
    return _verdict("incorrect", note, wrong if wrong is not None else [], **params)


def _expect_task(problem: Problem, task: str) -> None:
    if problem.task != task:
        raise InvalidInput("applin.check.not_applicable", field="kind")


def _student_matrix(answer: dict) -> Matrix:
    return Matrix(parse_matrix(answer.get("matrix"), "matrix", max_rows=MAX_SIZE, max_cols=MAX_SIZE))


def _student_integer(answer: dict) -> Expr:
    return parse_number(str(answer.get("value", "")), field="value")


def _check_new_matrix(problem: Problem, answer: dict) -> dict:
    assert problem.basis is not None
    n = problem.n
    p_matrix = Matrix(problem.basis)
    if expand(p_matrix.det()) == 0:
        raise InvalidInput("applin.check.not_a_basis", field="kind")
    a = Matrix(problem.rows)
    inverse = p_matrix.inv()
    expected = (inverse * a * p_matrix).applyfunc(expand)
    given = _student_matrix(answer)
    if given.shape != (n, n):
        return _incorrect("applin.check.new_matrix_shape")
    if _same(given, expected):
        return _verdict("correct")
    wrong = [f"{i},{j}" for i in range(n) for j in range(n) if expand(given[i, j] - expected[i, j]) != 0]
    if _same(given, (p_matrix * a * inverse).applyfunc(expand)):
        return _incorrect("applin.check.new_matrix_reversed", wrong)
    if _same(given, (a * p_matrix).applyfunc(expand)):
        return _incorrect("applin.check.new_matrix_half", wrong)
    if _same(given, a):
        return _incorrect("applin.check.new_matrix_unchanged", wrong)
    return _incorrect("applin.check.new_matrix", wrong)



@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (a basis other than the reference one) or `incorrect`, with a note on the likely mistake."""
    problem = _read(context)
    a = Matrix(problem.rows)
    n, p = problem.n, problem.p

    if kind == "applin.new_matrix":
        _expect_task(problem, "changement-base")
        return _check_new_matrix(problem, answer)

    if kind == "applin.image_vector":
        _expect_task(problem, "image-vecteur")
        assert problem.vector is not None
        expected = a * Matrix(problem.vector)
        given = _student_matrix(answer)
        if given.shape != (p, 1):
            return _incorrect("applin.check.image_shape")
        if _same(given, expected):
            return _verdict("correct")
        wrong = [f"{i},0" for i in range(p) if expand(given[i, 0] - expected[i, 0]) != 0]
        return _incorrect("applin.check.image_vector", wrong)

    _expect_task(problem, "noyau-image")
    reference = _kernel_basis(problem.rows)
    dim, rank = len(reference), _rank(problem.rows)

    if kind == "applin.kernel_dimension":
        given = _student_integer(answer)
        if given == dim:
            return _verdict("correct")
        if given == rank:
            return _incorrect("applin.check.kernel_is_rank", ["value"])
        if given > n or given < 0:
            return _incorrect("applin.check.kernel_dimension_range", ["value"], n=str(n))
        return _incorrect("applin.check.kernel_dimension", ["value"], n=str(n))

    if kind == "applin.rank":
        given = _student_integer(answer)
        if given == rank:
            return _verdict("correct")
        if given == p and p != rank:
            return _incorrect("applin.check.rank_rows", ["value"])
        if given > min(n, p) or given < 0:
            return _incorrect("applin.check.rank_range", ["value"], n=str(n), p=str(p))
        if given == dim:
            return _incorrect("applin.check.rank_is_kernel", ["value"])
        return _incorrect("applin.check.rank_theorem", ["value"], n=str(n))

    if kind == "applin.kernel_basis":
        if dim == 0:
            raise InvalidInput("applin.check.no_kernel_basis", field="kind")
        given = _student_matrix(answer)
        if given.rows != n:
            return _incorrect("applin.check.basis_shape")
        if given.cols != dim:
            return _incorrect("applin.check.basis_size", None, dim=str(dim))
        outside = [j for j in range(dim) if any(expand(c) != 0 for c in a * given[:, j])]
        if outside:
            wrong = [f"{i},{j}" for j in outside for i in range(n)]
            return _incorrect("applin.check.basis_not_in_kernel", wrong, column=str(outside[0] + 1))
        if given.rank() != dim:
            return _incorrect("applin.check.basis_dependent")
        if _same(given, Matrix.hstack(*[Matrix(v) for v in reference])):
            return _verdict("correct")
        return _verdict("valid-alternative", "applin.check.basis_alternative")

    if kind == "applin.nature":
        selected = answer.get("selected", [])
        if not isinstance(selected, list) or any(option not in NATURES for option in selected):
            raise InvalidInput("applin.check.nature_option", field="selected")
        truth = {"injective": dim == 0, "surjective": rank == p, "bijective": dim == 0 and rank == p}
        chosen = {option: option in selected for option in NATURES}
        wrong = [option for option in NATURES if chosen[option] != truth[option]]
        if not wrong:
            return _verdict("correct")
        # The most telling note first: a bijective map needs both properties.
        if chosen["bijective"] and not truth["bijective"]:
            return _incorrect("applin.check.nature_bijective_needs_both", wrong)
        if truth["bijective"] and not chosen["bijective"]:
            return _incorrect("applin.check.nature_bijective_missing", wrong)
        return _incorrect(f"applin.check.nature_{wrong[0]}", wrong)

    raise InvalidInput("applin.check.unknown", field="kind")


# ---------------------------------------------------------------------------
# Practice: new exercises
# ---------------------------------------------------------------------------

def _table(rng: random.Random, rows: int, cols: int, low: int, high: int) -> list[list[int]]:
    return [[rng.randint(low, high) for _ in range(cols)] for _ in range(rows)]


def _strings(rows: list[list[int]]) -> list[list[str]]:
    return [[str(c) for c in row] for row in rows]


def _of_rank(rng: random.Random, rows: int, cols: int, ranks: tuple[int, ...]) -> list[list[int]]:
    """A random small matrix of one of the wanted ranks, without a zero row."""
    while True:
        table = _table(rng, rows, cols, -3, 3)
        if Matrix(table).rank() in ranks and all(any(c != 0 for c in row) for row in table):
            return table


def _square_of_rank_two(rng: random.Random) -> list[list[int]]:
    """A 3x3 whose third row combines the first two."""
    while True:
        first, second = _table(rng, 2, 3, -3, 3)
        u, v = rng.choice([(1, 1), (1, -1), (2, 1), (-1, 2), (1, 2)])
        rows = [first, second, [u * x + v * y for x, y in zip(first, second, strict=True)]]
        if Matrix(rows[:2]).rank() == 2 and all(any(c != 0 for c in row) and all(abs(c) <= 5 for c in row) for row in rows):
            rng.shuffle(rows)
            return rows


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """An exercise to do by hand, with small integers: an image (1), a study of a 3x3 of rank 2 or of a 2x3 (2), a 3x4, a 4x3 or a change of basis in R^2 (3)."""
    rng = random.Random(seed)
    level = min(max(int(level), 1), 3)
    if level == 1:
        rows, cols = rng.choice([(2, 2), (2, 3)])
        matrix = _of_rank(rng, rows, cols, (1, 2))
        return {"matrix": _strings(matrix), "task": "image-vecteur", "vector": [str(rng.randint(-3, 3)) for _ in range(cols)]}
    if level == 2:
        matrix = _square_of_rank_two(rng) if rng.randrange(2) == 0 else _of_rank(rng, 2, 3, (2,))
        return {"matrix": _strings(matrix), "task": "noyau-image"}
    kind = rng.choice(["3x4", "4x3", "base"])
    if kind != "base":
        rows, cols = (3, 4) if kind == "3x4" else (4, 3)
        return {"matrix": _strings(_of_rank(rng, rows, cols, (2, 3))), "task": "noyau-image"}
    matrix = _table(rng, 2, 2, -3, 3)
    while True:
        basis = _table(rng, 2, 2, -3, 3)
        if abs(Matrix(basis).det()) in (1, 2, 3):
            return {"matrix": _strings(matrix), "task": "changement-base", "basis": _strings(basis)}

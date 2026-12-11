"""Matrix calculus: sum, difference, scalar multiple, products, transpose and powers (SPEC §12.1).

An operation that is not defined (sizes that do not match) is a normal result: the trace says why.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Expr, Integer, Matrix, expand, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...parsing import parse_entry, parse_number
from ...printing import to_latex
from ...trace.matrices import Grid, matrices, matrix_latex, par, parse_matrix
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "calcul-matriciel"
OPERATIONS = ("sum", "difference", "scalar", "product", "product-ba", "transpose", "power")
USES_B = ("sum", "difference", "product", "product-ba")
MAX_POWER = 5
TIMES = r" \times "


@dataclass
class Problem:
    operation: str
    a: list[list[Expr]]
    b: list[list[Expr]] | None
    scalar: Expr | None
    exponent: int | None


def _read(input: dict) -> Problem:
    operation = input.get("operation")
    if operation not in OPERATIONS:
        raise InvalidInput("calcul.error.operation", field="operation")
    a = parse_matrix(input.get("a"), "a")
    b = parse_matrix(input.get("b"), "b") if operation in USES_B else None
    scalar = None
    if operation == "scalar":
        raw = str(input.get("scalar", "")).strip()
        if not raw:
            raise InvalidInput("input.error.empty", field="scalar")
        scalar = parse_entry(raw, field="scalar")
    exponent = None
    if operation == "power":
        try:
            exponent = int(str(input.get("exponent", "")).strip())
        except ValueError:
            raise InvalidInput("calcul.error.exponent", field="exponent") from None
        if not 2 <= exponent <= MAX_POWER:
            raise InvalidInput("calcul.error.exponent", field="exponent")
    return Problem(operation, a, b, scalar, exponent)


def _echo(problem: Problem, input: dict) -> dict:
    """The input as the trace gives it back: only what the operation uses."""
    out: dict = {"operation": problem.operation, "a": input["a"]}
    if problem.b is not None:
        out["b"] = input["b"]
    if problem.scalar is not None:
        out["scalar"] = str(input["scalar"]).strip()
    if problem.exponent is not None:
        out["exponent"] = problem.exponent
    return out


def _dims(rows: list[list[Expr]]) -> tuple[int, int]:
    return len(rows), len(rows[0])


def _size(n: int, p: int) -> dict:
    return tex(rf"{n} \times {p}")


def _scalar_label(lam: Expr) -> str:
    if lam == 1:
        return ""
    if lam == -1:
        return "-"
    latex = to_latex(lam)
    return latex if lam.is_Number or lam.is_Symbol else rf"\left({latex}\right)"


def _label(problem: Problem) -> str:
    """The operation as it is written on paper."""
    if problem.operation == "scalar":
        assert problem.scalar is not None
        return f"{_scalar_label(problem.scalar)}A"
    if problem.operation == "power":
        return f"A^{{{problem.exponent}}}"
    return {"sum": "A + B", "difference": "A - B", "product": "AB", "product-ba": "BA", "transpose": r"{}^tA"}[problem.operation]


def _factors(problem: Problem) -> tuple[str, list[list[Expr]], str, list[list[Expr]]]:
    """Left and right factor of a product (names and entries); for a power, A and A."""
    if problem.operation == "product-ba":
        assert problem.b is not None
        return "B", problem.b, "A", problem.a
    if problem.operation == "product":
        assert problem.b is not None
        return "A", problem.a, "B", problem.b
    if problem.operation == "power":
        return "A", problem.a, "A", problem.a
    raise ValueError(problem.operation)


def _condition(problem: Problem) -> tuple[bool, tuple[int, int] | None]:
    """Whether the operation is defined, and the size of its result."""
    n, p = _dims(problem.a)
    op = problem.operation
    if op in ("sum", "difference"):
        assert problem.b is not None
        return (True, (n, p)) if _dims(problem.b) == (n, p) else (False, None)
    if op == "scalar":
        return True, (n, p)
    if op == "transpose":
        return True, (p, n)
    if op == "power":
        return (True, (n, p)) if n == p else (False, None)
    _, left, _, right = _factors(problem)
    (ln, lq), (rq, rp) = _dims(left), _dims(right)
    return (True, (ln, rp)) if lq == rq else (False, None)


def _exact(problem: Problem) -> Matrix | None:
    """The reference result, straight from SymPy; None when the operation is not defined."""
    possible, _ = _condition(problem)
    if not possible:
        return None
    a = Matrix(problem.a)
    op = problem.operation
    if op == "sum":
        out = a + Matrix(problem.b)
    elif op == "difference":
        out = a - Matrix(problem.b)
    elif op == "scalar":
        out = problem.scalar * a
    elif op == "transpose":
        out = a.T
    elif op == "power":
        out = a
        for _ in range(problem.exponent - 1):
            out = (out * a).applyfunc(expand)
    else:
        _, left, _, right = _factors(problem)
        out = Matrix(left) * Matrix(right)
    return out.applyfunc(expand)


def _rows(matrix: Matrix) -> list[list[Expr]]:
    return [[matrix[i, j] for j in range(matrix.cols)] for i in range(matrix.rows)]


def _same(first: Matrix, second: Matrix) -> bool:
    return first.shape == second.shape and all(expand(x - y) == 0 for x, y in zip(first, second, strict=True))


def _other_order(problem: Problem) -> tuple[str, Matrix | None] | None:
    """For AB or BA: the name of the other product and its value, None when it is not defined."""
    if problem.operation not in ("product", "product-ba"):
        return None
    other = Problem("product-ba" if problem.operation == "product" else "product", problem.a, problem.b, None, None)
    return _label(other), _exact(other)


def _produced(step: Step, rows: list[list[Expr]], derive) -> Grid:
    """Entries computed by `step`; `derive(i, j)` is the LaTeX of the computation before the `=`."""
    derivations = [[rf"c_{{{i + 1},{j + 1}}} = {derive(i, j)} = {to_latex(c)}" for j, c in enumerate(row)] for i, row in enumerate(rows)]
    return Grid.produced(step, rows, "entry", derivations)


def _cell(i: int, j: int, role: str) -> dict:
    return {"cells": [{"row": i, "col": j, "role": role}]}


def _wrapped(ref: str, expr: Expr) -> str:
    return rf"\left({ref}\right)" if par(expr).startswith(r"\left(") else ref


def _entrywise(trace: Trace, phase: str, problem: Problem, ga: Grid, gb: Grid, label: str) -> tuple[Step, Grid]:
    """Sum and difference: coefficient by coefficient."""
    op = problem.operation
    sign = 1 if op == "sum" else -1
    step = trace.step(f"calcul.{op}", phase)
    step.title = text(f"calcul.step.{op}")
    step.concept("somme-de-matrices")
    rows = [[expand(a + sign * b) for a, b in zip(ra, rb, strict=True)] for ra, rb in zip(ga.rows, gb.rows, strict=True)]
    joiner = "+" if op == "sum" else "-"
    out = _produced(step, rows, lambda i, j: f"{to_latex(ga.rows[i][j])} {joiner} {par(gb.rows[i][j])}")
    i, j = len(rows) - 1, 0
    step.add(
        paragraph(f"calcul.{op}.how"),
        matrices(f"{label} =", out.item()),
        paragraph(f"calcul.{op}.detail", row=plain(i + 1), col=plain(j + 1)),
        matrices(ga.item(highlight=_cell(i, j, "target")), joiner, gb.item(highlight=_cell(i, j, "target")), "=", out.item(highlight=_cell(i, j, "result"))),
        math(
            rf"c_{{{i + 1},{j + 1}}} = {ga.ref(i, j)} {joiner} {gb.ref(i, j, True)} = {trace.ref(out.ids[i][j])}",
            [ga.ids[i][j], gb.ids[i][j], out.ids[i][j]],
        ),
    )
    return step, out


def _scalar(trace: Trace, phase: str, problem: Problem, ga: Grid, lam_id: str, label: str) -> tuple[Step, Grid]:
    lam = problem.scalar
    assert lam is not None
    step = trace.step("calcul.scalar", phase)
    step.title = text("calcul.step.scalar")
    step.concept("multiplication-par-un-reel")
    rows = [[expand(lam * a) for a in row] for row in ga.rows]
    out = _produced(step, rows, lambda i, j: f"{par(lam)}{TIMES}{par(ga.rows[i][j])}")
    i, j = len(rows) - 1, 0
    step.add(
        paragraph("calcul.scalar.how", lam=val(lam_id)),
        matrices(f"{label} =", out.item()),
        paragraph("calcul.scalar.detail", row=plain(i + 1), col=plain(j + 1)),
        matrices(ga.item(highlight=_cell(i, j, "target")), r"\longrightarrow", out.item(highlight=_cell(i, j, "result"))),
        math(
            rf"c_{{{i + 1},{j + 1}}} = {_wrapped(trace.ref(lam_id), lam)}{TIMES}{ga.ref(i, j, True)} = {trace.ref(out.ids[i][j])}",
            [lam_id, ga.ids[i][j], out.ids[i][j]],
        ),
    )
    return step, out


def _transpose(trace: Trace, phase: str, ga: Grid) -> tuple[Step, Grid]:
    step = trace.step("calcul.transpose", phase)
    step.title = text("calcul.step.transpose")
    step.concept("transposee")
    rows = [list(column) for column in zip(*ga.rows, strict=True)]
    out = _produced(step, rows, lambda i, j: f"a_{{{j + 1},{i + 1}}}")
    i, j = len(rows) - 1, 0
    step.add(
        paragraph("calcul.transpose.how"),
        matrices(r"{}^tA =", out.item()),
        paragraph("calcul.transpose.detail", row=plain(i + 1), col=plain(j + 1)),
        matrices(ga.item(highlight=_cell(j, i, "target")), r"\longrightarrow", out.item(highlight=_cell(i, j, "result"))),
        math(rf"c_{{{i + 1},{j + 1}}} = a_{{{j + 1},{i + 1}}} = {trace.ref(out.ids[i][j])}", [ga.ids[j][i], out.ids[i][j]]),
    )
    return step, out


def _multiply(trace: Trace, step: Step, left: Grid, right: Grid, lname: str, rname: str, open_first: bool) -> Grid:
    """The product of two grids, with one titled child step per coefficient ("ligne par colonne")."""
    n, q, p = left.n, left.p, right.p
    values = [[expand(sum((left.rows[i][k] * right.rows[k][j] for k in range(q)), Integer(0))) for j in range(p)] for i in range(n)]
    children: dict[tuple[int, int], Step] = {}
    ids: list[list[str]] = []
    for i in range(n):
        ids.append([])
        for j in range(p):
            child = step.child("calcul.coefficient")
            child.collapsed = not (open_first and (i, j) == (0, 0))
            line = " + ".join(rf"{par(left.rows[i][k])}{TIMES}{par(right.rows[k][j])}" for k in range(q))
            vid = child.value(values[i][j], "entry", derivation=rf"c_{{{i + 1},{j + 1}}} = {line} = {to_latex(values[i][j])}")
            child.title = text("calcul.coefficient.title", row=plain(i + 1), col=plain(j + 1), value=val(vid))
            children[(i, j)] = child
            ids[i].append(vid)
    out = Grid(trace, values, ids)
    step.add(matrices(left.item(), TIMES.strip(), right.item(), "=", out.item()))
    for (i, j), child in children.items():
        terms = [f"{left.ref(i, k, True)}{TIMES}{right.ref(k, j, True)}" for k in range(q)]
        refs = [x for k in range(q) for x in (left.ids[i][k], right.ids[k][j])]
        child.add(
            paragraph("calcul.coefficient.how", row=plain(i + 1), col=plain(j + 1), lname=tex(lname), rname=tex(rname)),
            matrices(
                left.item(highlight={"rows": [{"row": i, "role": "target"}]}),
                TIMES.strip(),
                right.item(highlight={"cols": [{"col": j, "role": "target"}]}),
                "=",
                out.item(highlight=_cell(i, j, "result")),
            ),
            math(rf"c_{{{i + 1},{j + 1}}} = {' + '.join(terms)} = {trace.ref(ids[i][j])}", [*dict.fromkeys(refs), ids[i][j]]),
        )
    return out


def _condition_step(trace: Trace, problem: Problem, possible: bool, shape: tuple[int, int] | None) -> Step:
    phase = trace.phase("condition", "calcul.phase.condition")
    step = trace.step("calcul.condition", phase)
    step.title = text("calcul.step.condition")
    op = problem.operation
    family = "product" if op == "product-ba" else op
    params: dict = {}
    if op in ("sum", "difference", "product", "product-ba"):
        lname, left, rname, right = ("A", problem.a, "B", problem.b) if op in ("sum", "difference") else _factors(problem)
        assert right is not None
        (ln, lq), (rq, rp) = _dims(left), _dims(right)
        params = {
            "lname": tex(lname), "rname": tex(rname), "lsize": _size(ln, lq), "rsize": _size(rq, rp),
            "lrows": plain(ln), "lcols": plain(lq), "rrows": plain(rq), "rcols": plain(rp),
        }
    else:
        n, p = _dims(problem.a)
        params = {"asize": _size(n, p), "arows": plain(n), "acols": plain(p), "k": plain(problem.exponent or 0)}
    step.add(paragraph(f"calcul.condition.{family}.{'ok' if possible else 'fail'}", **params))
    if possible and shape:
        step.add(paragraph("calcul.condition.size", size=_size(*shape)))
    step.concept("matrice")
    return step


def _order_notes(problem: Problem, possible: bool) -> list[dict]:
    """What to say about the other order of a product."""
    other = _other_order(problem)
    if other is None:
        return []
    name, value = other
    if possible and value is None:
        return [callout("remark", "calcul.one_order_only", other=tex(name))]
    if not possible and value is not None:
        return [callout("remark", "calcul.other_order_defined", other=tex(name))]
    if possible and value is not None:
        mine = _exact(problem)
        assert mine is not None
        if not _same(mine, value):
            return [callout("warning", "calcul.noncommutative")]
    return []


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _read(input)
    trace = Trace(PAGE, _echo(problem, input), options.get("locale", "fr"))
    op = problem.operation
    label = _label(problem)
    ga = Grid.from_input(trace, problem.a, "entry")
    gb = Grid.from_input(trace, problem.b, "entry") if problem.b is not None else None
    lam_id = trace.value(problem.scalar, "entry") if problem.scalar is not None else None

    operands: list = ["A =", ga.item()]
    if gb is not None:
        operands += ["B =", gb.item()]
    trace.intro = [paragraph(f"calcul.intro.{op}", op=tex(label)), matrices(*operands)]

    possible, shape = _condition(problem)
    condition = _condition_step(trace, problem, possible, shape)
    questions: list[dict] = [{
        "id": "possible", "kind": "calcul.possible", "stepId": condition.id, "answerType": "choice", "prompt": text("calcul.q.possible", op=tex(label)),
        "options": [{"id": "yes", "key": "calcul.q.yes"}, {"id": "no", "key": "calcul.q.no"}], "decomposes": False,
    }]

    if not possible or shape is None:
        trace.conclusion = [result("calcul.conclusion.impossible", tone="rejected", op=tex(label)), *_order_notes(problem, False)]
        trace.summary = {"possible": False, "rows": None, "cols": None, "result": None}
        trace.questions = questions
        return trace.to_dict()

    phase = trace.phase("calcul", "calcul.phase.calcul")
    if op in ("sum", "difference"):
        assert gb is not None
        compute, out = _entrywise(trace, phase, problem, ga, gb, label)
    elif op == "scalar":
        assert lam_id is not None
        compute, out = _scalar(trace, phase, problem, ga, lam_id, label)
    elif op == "transpose":
        compute, out = _transpose(trace, phase, ga)
    elif op == "power":
        current = ga
        for k in range(2, (problem.exponent or 2) + 1):
            previous = "A" if k == 2 else f"A^{{{k - 1}}}"
            compute = trace.step("calcul.power", phase)
            compute.title = text("calcul.step.power", power=tex(f"A^{{{k}}}"))
            compute.concept("puissance-de-matrice", "produit-matriciel")
            compute.add(paragraph("calcul.power.how", power=tex(f"A^{{{k}}}"), previous=tex(previous)))
            current = _multiply(trace, compute, current, ga, previous, "A", open_first=False)
        out = current
    else:
        lname, _, rname, _ = _factors(problem)
        left, right = (ga, gb) if op == "product" else (gb, ga)
        assert left is not None and right is not None
        compute = trace.step("calcul.product", phase)
        compute.title = text("calcul.step.product", name=tex(label))
        compute.concept("produit-matriciel")
        compute.add(paragraph("calcul.product.how", lname=tex(lname), rname=tex(rname)))
        out = _multiply(trace, compute, left, right, lname, rname, open_first=True)

    n, p = _dims(out.rows)
    trace.conclusion = [
        result("calcul.conclusion", expr=tex(rf"{label} = {matrix_latex(out.rows)}"), size=_size(n, p)),
        *_order_notes(problem, True),
    ]
    trace.summary = {"possible": True, "rows": n, "cols": p, "result": [[srepr(c) for c in row] for row in out.rows]}
    questions.append({
        "id": "size", "kind": "calcul.size", "stepId": condition.id, "answerType": "expressions", "prompt": text("calcul.q.size", op=tex(label)),
        "options": [{"id": "rows", "key": "calcul.q.rows"}, {"id": "cols", "key": "calcul.q.cols"}], "decomposes": False,
    })
    questions.append({
        "id": "result", "kind": "calcul.result", "stepId": compute.id, "answerType": "matrix", "prompt": text("calcul.q.result", op=tex(label)),
        "shape": {"rows": n, "cols": p}, "decomposes": False,
    })
    trace.questions = questions
    return trace.to_dict()


def _verdict(value: str, note: str | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    return out


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct` or `incorrect` (with a note that names the likely mistake)."""
    problem = _read(context)
    possible, shape = _condition(problem)

    if kind == "calcul.possible":
        choice = answer.get("choice")
        if choice not in ("yes", "no"):
            raise InvalidInput("calcul.check.no_choice", field="choice")
        if (choice == "yes") == possible:
            return _verdict("correct")
        return _verdict("incorrect", "calcul.check.possible.yes" if possible else "calcul.check.possible.no")

    if not possible or shape is None:
        raise InvalidInput("calcul.check.not_defined", field="kind")
    expected = _exact(problem)
    assert expected is not None

    if kind == "calcul.size":
        typed = answer.get("values", {}) or {}
        given = {key: parse_number(str(typed.get(key, "")), field=f"values.{key}") for key in ("rows", "cols")}
        wrong = [key for key, want in zip(("rows", "cols"), shape, strict=True) if given[key] != want]
        if not wrong:
            return _verdict("correct")
        swapped = given["rows"] == shape[1] and given["cols"] == shape[0]
        return {**_verdict("incorrect", "calcul.check.size_swapped" if swapped else "calcul.check.size"), "wrong": wrong}

    if kind == "calcul.result":
        given = Matrix(parse_matrix(answer.get("matrix"), "matrix"))
        if given.shape != expected.shape:
            return {**_verdict("incorrect", "calcul.check.shape"), "wrong": []}
        if _same(given, expected):
            return _verdict("correct")
        note = "calcul.check.result"
        if problem.operation in ("product", "product-ba"):
            _, left, _, right = _factors(problem)
            if _dims(left) == _dims(right) and _same(given, Matrix([[a * b for a, b in zip(r1, r2, strict=True)] for r1, r2 in zip(left, right, strict=True)]).applyfunc(expand)):
                note = "calcul.check.entrywise"
            else:
                other = _other_order(problem)
                if other and other[1] is not None and _same(given, other[1]):
                    note = "calcul.check.other_order"
        elif problem.operation == "difference" and _same(given, -expected):
            note = "calcul.check.reversed"
        elif problem.operation == "transpose" and _same(given, Matrix(problem.a)):
            note = "calcul.check.not_changed"
        return {**_verdict("incorrect", note), "wrong": []}

    raise InvalidInput("calcul.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """An exercise a student can finish by hand: small integers and small sizes."""
    rng = random.Random(seed)
    level = min(max(int(level), 1), 3)

    def grid(n: int, p: int, low: int, high: int) -> list[list[str]]:
        return [[str(rng.randint(low, high)) for _ in range(p)] for _ in range(n)]

    scalar, exponent = str(rng.choice([-3, -2, 2, 3, 4])), 2
    if level == 1:
        n, p = rng.choice([2, 3]), rng.choice([2, 3])
        operation = rng.choice(["sum", "scalar", "transpose"])
        a, b = grid(n, p, -5, 5), grid(n, p, -5, 5)
    elif level == 2:
        n, q, p = (rng.choice([2, 3]) for _ in range(3))
        operation = "product"
        a, b = grid(n, q, -4, 5), grid(q, p, -4, 5)
    else:
        operation = rng.choice(["product", "power"])
        if operation == "power":
            exponent = rng.choice([2, 3])
            a, b = grid(3, 3, -2, 3), grid(3, 3, -2, 3)
        else:
            a, b = grid(3, 3, -4, 5), grid(3, 3, -4, 5)
    return {"a": a, "b": b, "scalar": scalar, "exponent": exponent, "operation": operation}

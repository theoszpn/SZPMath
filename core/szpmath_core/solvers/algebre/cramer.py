"""Cramer's formulas for a square linear system (SPEC §11.2, §12.1).

The method (digest M3.5): compute `D`, the determinant of the matrix of the system; when it is
not zero, each unknown is `x_i = D_i / D`, where `D_i` is `D` with its column `i` replaced by the
column of right-hand sides. When `D = 0` the formulas do not apply and the page says so. Every
determinant is computed and explained by the shared method (`methods.determinant`).
"""

from __future__ import annotations

import random

from sympy import Expr, Integer, Matrix, cancel, expand, simplify, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import determinant as method
from ...parsing import parse_expression
from ...printing import to_latex
from ...trace.matrices import Grid, matrices, par, parse_matrix
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val
from .pivot_gauss import System

PAGE = "cramer"
MIN_ORDER = 2
MAX_ORDER = 4


# ---------------------------------------------------------------------------
# Reading and exact values
# ---------------------------------------------------------------------------

def _parse(matrix: object) -> list[list[Expr]]:
    """The augmented matrix (A | b) of a square system of 2 to 4 equations."""
    rows = parse_matrix(matrix, max_rows=MAX_ORDER, max_cols=MAX_ORDER + 1)
    if len(rows) < MIN_ORDER or len(rows[0]) != len(rows) + 1:
        raise InvalidInput("cramer.error.shape", field="matrix")
    return rows


def _split(rows: list[list[Expr]]) -> tuple[list[list[Expr]], list[Expr]]:
    n = len(rows)
    return [list(row[:n]) for row in rows], [row[n] for row in rows]


def _det(rows: list[list[Expr]]) -> Expr:
    return expand(Matrix(rows).det(method="berkowitz"))


def _with_column(a: list[list[Expr]], b: list[Expr], j: int) -> list[list[Expr]]:
    return [[b[i] if k == j else c for k, c in enumerate(row)] for i, row in enumerate(a)]


def _with_row(a: list[list[Expr]], b: list[Expr], i: int) -> list[list[Expr]]:
    return [list(b) if k == i else list(row) for k, row in enumerate(a)]


def _names(rows: list[list[Expr]]) -> dict:
    return {symbol.name: symbol for row in rows for c in row for symbol in c.free_symbols}


def _unknown(i: int) -> str:
    return rf"x_{{{i + 1}}}"


def _numerator(i: int) -> str:
    return rf"D_{{{i + 1}}}"


# ---------------------------------------------------------------------------
# The solver
# ---------------------------------------------------------------------------

@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    rows = _parse(input.get("matrix"))
    n = len(rows)
    trace = Trace(PAGE, {"matrix": input["matrix"]}, options.get("locale", "fr"))

    system = System(trace, rows)  # every entry of (A | b) is a value of the trace
    trace.intro = [paragraph("cramer.intro", n=plain(n)), system.block()]
    a_rows, b = _split(rows)
    coefficients = Grid(trace, a_rows, [list(ids[:n]) for ids in system.ids])
    b_ids = [ids[n] for ids in system.ids]
    rhs = Grid(trace, [[c] for c in b], [[i] for i in b_ids])

    total = _det(a_rows)
    cramer = total != 0
    parametric = not total.is_number

    # ----- Phase 1: the determinant of the system -----
    phase = trace.phase("determinant", "cramer.phase.determinant")
    d_step = trace.step("cramer.determinant", phase)
    d_step.title = text("cramer.step.D")
    d_step.concept("systeme-de-cramer")
    d_step.add(paragraph("cramer.D.intro"), matrices("A =", coefficients.item(), r"\quad b =", rhs.item()))
    d_value = method.explain(d_step, coefficients, "D")

    decision = trace.step("cramer.decision", phase)
    decision.title = text("cramer.step.decision")
    decision.concept("systeme-de-cramer")
    decision.add(paragraph("cramer.decision.parameter" if parametric else "cramer.decision.yes" if cramer else "cramer.decision.no", D=val(d_value)))

    questions: list[dict] = [
        {"id": "D", "kind": "cramer.D", "stepId": d_step.id, "answerType": "expression", "prompt": text("cramer.q.D"), "decomposes": False},
    ]
    if not parametric:
        questions.append({
            "id": "cramer", "kind": "cramer.is_cramer", "stepId": decision.id, "answerType": "choice", "prompt": text("cramer.q.is_cramer"),
            "options": [{"id": "yes", "key": "cramer.q.is_cramer.yes"}, {"id": "no", "key": "cramer.q.is_cramer.no"}], "decomposes": False,
        })

    if not cramer:
        trace.conclusion = [result("cramer.conclusion.zero", tone="rejected", D=val(d_value))]
        trace.summary = {"order": n, "D": srepr(total), "cramer": False, "Di": None, "solution": None}
        trace.questions = questions
        return trace.to_dict()

    # ----- Phase 2: one determinant per unknown -----
    phase = trace.phase("inconnues", "cramer.phase.inconnues")
    steps: list[Step] = []
    numerators: list[Expr] = []
    solution: list[Expr] = []
    solution_ids: list[str] = []
    for i in range(n):
        name, unknown = _numerator(i), _unknown(i)
        step = trace.step("cramer.unknown", phase)
        step.title = text("cramer.step.Di", D=tex(name), x=tex(unknown))
        step.concept("systeme-de-cramer")
        grid = coefficients.with_column(i, b, b_ids)
        step.add(paragraph("cramer.Di.replace", D=tex(name), col=plain(i + 1)))
        # The replaced column is marked on the determinant as the shared method first shows it.
        di_value = method.explain(step, grid, name, fold_from=0, mark={"cols": [{"col": i, "role": "changed"}]})
        di = _det(grid.rows)

        x = cancel(di / total)
        written = rf"\frac{{{to_latex(di)}}}{{{to_latex(total)}}}"
        # The quotient is already written as it will stay (numbers in lowest terms, or a parameter that does not simplify).
        lowest_terms = (di.is_Integer and total.is_Integer and x.is_Rational and x.q != 1 and (x.p, x.q) == (di, total)) or to_latex(x) == written
        derivation = rf"{unknown} = \frac{{{to_latex(di)}}}{{{to_latex(total)}}}" + ("" if lowest_terms else rf" = {to_latex(x)}")
        # With minors to read (order 3 and more) the detail comes first: the quotient closes the step as an open sub-step,
        # after the folded minors, instead of sitting before them.
        detailed = bool(step.blocks) and step.blocks[-1].get("type") == "paragraph" and step.blocks[-1]["text"]["key"] == "det.minors.below"
        target = step.child("cramer.quotient") if detailed else step
        if detailed:
            target.title = text("cramer.step.quotient", x=tex(unknown), D=tex(name))
        x_value = target.value(x, "result", derivation=derivation, concepts=("systeme-de-cramer",))
        fraction = rf"\frac{{{trace.ref(di_value)}}}{{{trace.ref(d_value)}}}"
        symbolic = rf"{unknown} = \frac{{{name}}}{{D}}"
        if lowest_terms:
            line = math(rf"{symbolic} = {trace.ref(x_value)}", [di_value, d_value, x_value])
        else:
            line = math(rf"{symbolic} = {fraction} = {trace.ref(x_value)}", [di_value, d_value, x_value])
        target.add(paragraph("cramer.Di.quotient", x=tex(unknown), D=tex(name)), line)

        steps.append(step)
        numerators.append(di)
        solution.append(x)
        solution_ids.append(x_value)

    # ----- Conclusion -----
    shown = r",\ ".join(rf"{_unknown(i)} = {to_latex(x)}" for i, x in enumerate(solution))
    trace.conclusion = [result("cramer.conclusion.parameter" if parametric else "cramer.conclusion", solution=tex(shown))]
    first = [(a_rows[0][j], solution[j]) for j in range(n) if a_rows[0][j] != 0]
    left = sum((a * x for a, x in first), Integer(0))
    right = b[0] if cancel(left - b[0]) == 0 else cancel(left)
    products = " + ".join(rf"{par(a)} \times {par(x)}" for a, x in first)
    trace.conclusion += [
        paragraph("cramer.verify"),
        math(rf"{products} = {to_latex(right)}"),
        callout("alternative", "cramer.alternative"),
    ]

    trace.summary = {"order": n, "D": srepr(total), "cramer": True, "Di": [srepr(d) for d in numerators], "solution": [srepr(x) for x in solution]}
    questions.append({
        "id": "Di", "kind": "cramer.Di", "stepId": steps[0].id, "answerType": "expressions", "prompt": text("cramer.q.Di"),
        "options": [{"id": str(i), "latex": _numerator(i)} for i in range(n)], "decomposes": False,
    })
    questions.append({
        "id": "solution", "kind": "cramer.solution", "stepId": steps[-1].id, "answerType": "expressions", "prompt": text("cramer.q.solution"),
        "options": [{"id": str(i), "latex": _unknown(i)} for i in range(n)], "decomposes": False,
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


def _incorrect(note: str, wrong: list[str], **params: str) -> dict:
    return {**_verdict("incorrect", note, **params), "wrong": wrong}


def _same(first: Expr, second: Expr) -> bool:
    return expand(first - second) == 0


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct` or `incorrect`, with the option ids that are wrong and a note on the typical mistake."""
    rows = _parse(context.get("matrix"))
    n = len(rows)
    names = _names(rows)
    a_rows, b = _split(rows)
    total = _det(a_rows)

    if kind == "cramer.D":
        given = parse_expression(str(answer.get("value", "")), names=names, field="value")
        if _same(given, total):
            return _verdict("correct")
        return _incorrect("cramer.check.D_sign" if _same(given, -total) else "cramer.check.D", ["value"])

    if kind == "cramer.is_cramer":
        choice = str(answer.get("choice", ""))
        if choice not in ("yes", "no"):
            raise InvalidInput("cramer.check.no_choice", field="choice")
        if (choice == "yes") == (total != 0):
            return _verdict("correct")
        return _incorrect("cramer.check.cramer_zero" if choice == "yes" else "cramer.check.cramer_nonzero", [choice])

    if kind not in ("cramer.Di", "cramer.solution"):
        raise InvalidInput("cramer.check.unknown", field="kind")
    if total == 0:
        raise InvalidInput("cramer.check.not_cramer", field="kind")

    typed = answer.get("values", {}) or {}
    numerators = [_det(_with_column(a_rows, b, i)) for i in range(n)]

    def read(i: int) -> Expr | None:
        try:
            return parse_expression(str(typed.get(str(i), "")), names=names, field=f"values.{i}")
        except InvalidInput:
            return None

    wrong: list[str] = []
    notes: list[tuple[str, dict]] = []

    if kind == "cramer.Di":
        by_row = [_det(_with_row(a_rows, b, r)) for r in range(n)]
        for i in range(n):
            given = read(i)
            if given is not None and _same(given, numerators[i]):
                continue
            wrong.append(str(i))
            if given is None:
                continue
            other = next((j for j in range(n) if j != i and _same(given, numerators[j])), None)
            if other is not None:
                notes.append(("cramer.check.Di_column", {"D": _numerator(i), "other": _numerator(other), "col": str(i + 1)}))
            elif any(_same(given, d) for d in by_row):
                notes.append(("cramer.check.Di_row", {"D": _numerator(i), "col": str(i + 1)}))
        if not wrong:
            return _verdict("correct")
        # The most telling note first: a wrong column, then a row instead of a column.
        ranked = sorted(notes, key=lambda note: note[0] != "cramer.check.Di_column")
        key, params = ranked[0] if ranked else ("cramer.check.Di", {})
        return _incorrect(key, wrong, **params)

    for i in range(n):
        expected = cancel(numerators[i] / total)
        given = read(i)
        if given is not None and simplify(given - expected) == 0:
            continue
        wrong.append(str(i))
        if given is None:
            continue
        if simplify(given - numerators[i]) == 0:
            notes.append(("cramer.check.solution_numerator", {"x": _unknown(i), "D": _numerator(i)}))
        elif numerators[i] != 0 and simplify(given * numerators[i] - total) == 0:
            notes.append(("cramer.check.solution_inverted", {"x": _unknown(i), "D": _numerator(i)}))
    if not wrong:
        return _verdict("correct")
    key, params = notes[0] if notes else ("cramer.check.solution", {})
    return _incorrect(key, wrong, **params)


# ---------------------------------------------------------------------------
# Practice: new exercises
# ---------------------------------------------------------------------------

def _zeroed(rng: random.Random, rows: list[list[int]], count: int) -> None:
    n = len(rows)
    for i, j in rng.sample([(i, j) for i in range(n) for j in range(n)], count):
        rows[i][j] = 0


def _augment(a: list[list[int]], b: list[int]) -> list[list[Expr]]:
    return [[Integer(c) for c in row] + [Integer(b[i])] for i, row in enumerate(a)]


def _draw(rng: random.Random, level: int) -> list[list[Expr]] | None:
    """One candidate system, or None when it does not suit the level."""
    if level <= 1:
        a = [[rng.randint(-4, 5) for _ in range(2)] for _ in range(2)]
        x = [rng.randint(-4, 5) for _ in range(2)]
        d = Matrix(a).det()
        if not 2 <= abs(d) <= 12:
            return None
        return _augment(a, list(Matrix(a) * Matrix(x)))
    if level == 2:
        a = [[rng.randint(-3, 4) for _ in range(3)] for _ in range(3)]
        _zeroed(rng, a, rng.choice([2, 3]))
        x = [rng.randint(-3, 3) for _ in range(3)]
        if not 2 <= abs(Matrix(a).det()) <= 12:
            return None
        return _augment(a, list(Matrix(a) * Matrix(x)))
    if rng.randrange(4) == 0:  # a system with D = 0, built from a dependency between the rows
        first = [rng.randint(-3, 4) for _ in range(3)]
        second = [rng.randint(-3, 4) for _ in range(3)]
        u, v = rng.choice([(1, 1), (1, -1), (2, 1), (-1, 2), (2, -1)])
        a = [first, second, [u * p + v * q for p, q in zip(first, second, strict=True)]]
        if Matrix(a).rank() != 2:
            return None
        rng.shuffle(a)
        return _augment(a, [rng.randint(-5, 5) for _ in range(3)])
    a = [[rng.randint(-4, 5) for _ in range(3)] for _ in range(3)]
    _zeroed(rng, a, rng.choice([1, 2]))
    b = [rng.randint(-6, 6) for _ in range(3)]
    d = Matrix(a).det()
    if not 2 <= abs(d) <= 15:
        return None
    solution = Matrix(a).LUsolve(Matrix(b))
    if all(s.is_Integer for s in solution):
        return None
    return _augment(a, b)


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """An exercise to finish by hand: level 1 a 2x2 with an integer solution, level 2 a 3x3 with zeros, level 3 fractions or D = 0."""
    rng = random.Random(seed)
    while True:
        rows = _draw(rng, level)
        if rows is not None:
            return {"matrix": [[str(c) for c in row] for row in rows]}

"""Determinant of a square matrix (SPEC §11.2, §12.1). The method itself is shared:
`szpmath_core.methods.determinant`."""

from __future__ import annotations

import random

from sympy import Expr, Integer, Matrix, expand, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import determinant as method
from ...parsing import parse_expression
from ...trace.matrices import Grid, matrices, parse_matrix
from ...trace.model import Trace, callout, paragraph, plain, result, tex, text, val

PAGE = "determinant"
MAX_ORDER = 5


def _parse(matrix: object) -> list[list[Expr]]:
    return parse_matrix(matrix, max_rows=MAX_ORDER, max_cols=MAX_ORDER, square=True)


def _exact(rows: list[list[Expr]]) -> Expr:
    return expand(Matrix(rows).det(method="berkowitz"))


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    rows = _parse(input.get("matrix"))
    trace = Trace(PAGE, {"matrix": input["matrix"]}, options.get("locale", "fr"))
    n = len(rows)
    grid = Grid.from_input(trace, rows, "entry")
    trace.intro = [paragraph("determinant.intro", n=plain(n)), matrices("A =", grid.item())]

    decision = method.plan(rows)
    phase = trace.phase("calcul", "determinant.phase.calcul")
    step = trace.step("determinant.compute", phase)
    step.title = text(f"determinant.step.{decision['method']}")
    if decision["method"] == "order2":
        step.add(paragraph("determinant.order2"))
    value = method.explain(step, grid, r"\det(A)")
    if decision["method"] in ("expansion", "operation"):
        # Before the sentence that announces the minors, which closes the step.
        step.blocks.insert(len(step.blocks) - 1, callout("alternative", "determinant.alternative"))

    total = _exact(rows)
    trace.conclusion = [result("determinant.conclusion", value=val(value))]
    if not total.is_number:
        trace.conclusion.append(callout("remark", "determinant.invertible.parameter"))
    else:
        trace.conclusion.append(callout("remark", "determinant.invertible" if total != 0 else "determinant.not_invertible"))

    axis, index, _ = method.choose_line(rows)
    trace.summary = {"order": n, "determinant": srepr(total), "method": decision["method"], "line": [axis, index]}

    # Checkpoints: the line, the cofactors along it, the value. The first two only make sense for an expansion.
    if n >= 3 and decision["method"] in ("expansion", "operation"):
        lines = [("row", i) for i in range(n)] + [("col", j) for j in range(n)]
        trace.questions.append({
            "id": "line", "kind": "determinant.line", "stepId": step.id, "answerType": "choice", "prompt": text("determinant.q.line"),
            "options": [{"id": f"{a}:{k}", "latex": method.line_label(a, k)} for a, k in lines], "decomposes": False,
        })
        trace.questions.append({
            "id": "cofactors", "kind": "determinant.cofactors", "stepId": step.id, "answerType": "expressions",
            "prompt": text("determinant.q.cofactors", line=tex(method.line_label(axis, index))),
            "options": [{"id": f"{i},{j}", "latex": rf"A_{{{i + 1},{j + 1}}}"} for i, j in method.expansion_terms(rows, axis, index)], "decomposes": False,
        })
    trace.questions.append({"id": "value", "kind": "determinant.value", "stepId": step.id, "answerType": "expression", "prompt": text("determinant.q.value"), "decomposes": False})
    return trace.to_dict()


def _names(rows: list[list[Expr]]) -> dict:
    return {symbol.name: symbol for row in rows for c in row for symbol in c.free_symbols}


def _verdict(value: str, note: str | None = None, **params: str) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = params
    return out


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (accepted, with a note), or `incorrect`."""
    rows = _parse(context.get("matrix"))
    names = _names(rows)

    if kind == "determinant.line":
        axis, _, index = str(answer.get("choice", "")).partition(":")
        if axis not in ("row", "col") or not index.isdigit() or int(index) >= len(rows):
            raise InvalidInput("determinant.check.no_line", field="choice")
        best_axis, best_index, best = method.choose_line(rows)
        line = [rows[int(index)][k] if axis == "row" else rows[k][int(index)] for k in range(len(rows))]
        if sum(1 for c in line if c == 0) == best:
            return _verdict("correct")
        return _verdict("valid-alternative", "determinant.check.line_alternative", line=method.line_label(best_axis, best_index))

    if kind == "determinant.cofactors":
        axis, index, _ = method.choose_line(rows)
        typed = answer.get("values", {}) or {}
        wrong, minors_given = [], True
        for i, j in method.expansion_terms(rows, axis, index):
            minor = expand(Matrix(rows).minor_submatrix(i, j).det(method="berkowitz"))
            cofactor = -minor if (i + j) % 2 else minor
            try:
                given = parse_expression(str(typed.get(f"{i},{j}", "")), names=names, field=f"values.{i},{j}")
            except InvalidInput:
                wrong.append(f"{i},{j}")
                minors_given = False
                continue
            if expand(given - cofactor) != 0:
                wrong.append(f"{i},{j}")
                minors_given = minors_given and expand(given - minor) == 0
        if wrong:
            return {"verdict": "incorrect", "noteKey": "determinant.check.cofactor_sign" if minors_given else "determinant.check.cofactors", "params": {}, "wrong": wrong}
        return _verdict("correct")

    if kind == "determinant.value":
        given = parse_expression(str(answer.get("value", "")), names=names, field="value")
        total = _exact(rows)
        if expand(given - total) == 0:
            return _verdict("correct")
        return {**_verdict("incorrect", "determinant.check.value_sign" if expand(given + total) == 0 else "determinant.check.value"), "wrong": ["value"]}

    raise InvalidInput("determinant.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """An exercise a student can finish by hand: small integers, and zeros where the order grows."""
    rng = random.Random(seed)
    while True:
        if level <= 1:
            n = rng.choice([2, 3])
            rows = [[Integer(rng.randint(-5, 5)) for _ in range(n)] for _ in range(n)]
            if n == 3:  # two zeros in one line: a single well-chosen expansion
                axis, index = rng.choice(["row", "col"]), rng.randrange(3)
                for k in rng.sample(range(3), 2):
                    i, j = (index, k) if axis == "row" else (k, index)
                    rows[i][j] = Integer(0)
        elif level == 2:
            n = 3
            rows = [[Integer(rng.randint(-4, 5)) for _ in range(n)] for _ in range(n)]
        else:
            n = 4
            rows = [[Integer(rng.randint(-3, 4)) for _ in range(n)] for _ in range(n)]
            for i, j in rng.sample([(i, j) for i in range(n) for j in range(n)], 6):
                rows[i][j] = Integer(0)
        total = Matrix(rows).det()
        decision = method.plan(rows)["method"]
        if abs(total) > 90 or decision in ("zero", "triangular") or (level >= 2 and decision not in ("expansion", "operation")):
            continue
        if level >= 2 and total == 0:
            continue
        return {"matrix": [[str(c) for c in row] for row in rows]}

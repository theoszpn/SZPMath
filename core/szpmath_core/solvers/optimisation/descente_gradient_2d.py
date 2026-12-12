"""Gradient descent on a function of two variables (SPEC §11.6, §12.6).

From a starting point, each iteration moves by the step `eta` against the gradient, then
compares the values of the function before and after. The page takes polynomials, so that
every iterate stays an exact rational; when the fractions become too long it stops and says so.
"""

from __future__ import annotations

import random

from sympy import Expr, Integer, Poly, Rational, Symbol, ceiling, expand, floor, srepr
from sympy import diff as differentiate

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import derivees
from ...parsing import DECISION_NAMES, parse_expression, parse_number
from ...printing import decimal_latex, point_latex, to_latex
from ...trace.figures import cell, plot, sample, table
from ...trace.matrices import par
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "descente-gradient-2d"
MAX_ITERATIONS = 10
MAX_DEGREE = 6
# Beyond this size of a numerator or a denominator, one more iteration is not readable any more.
TOO_LONG = 10**40
FAMILIES = (("x", "y"), ("x1", "x2"))
APPROX = r"\approx"
Point = tuple[Rational, Rational]


class Problem:
    def __init__(self, input: dict):
        f = parse_expression(str(input.get("f", "")), DECISION_NAMES, field="f")
        used = {s.name for s in f.free_symbols}
        family = next((names for names in FAMILIES if used <= set(names)), None)
        if family is None:
            raise InvalidInput("dg2.error.variables", field="f")
        self.symbols: tuple[Symbol, Symbol] = tuple(Symbol(name, real=True) for name in family)  # type: ignore[assignment]
        poly = f.as_poly(*self.symbols)
        if poly is None or not all(c.is_Rational for c in poly.coeffs()):
            raise InvalidInput("dg2.error.not_polynomial", field="f")
        if poly.total_degree() < 1:
            raise InvalidInput("dg2.error.constant", field="f")
        if poly.total_degree() > MAX_DEGREE:
            raise InvalidInput("dg2.error.degree", field="f")
        self.f = expand(f)
        self.degree = poly.total_degree()
        self.gradient = [expand(differentiate(self.f, s)) for s in self.symbols]
        self.start: Point = (parse_number(str(input.get("x0", "")), field="x0"), parse_number(str(input.get("y0", "")), field="y0"))
        self.eta = parse_number(str(input.get("step", "")), field="step")
        if self.eta <= 0:
            raise InvalidInput("dg2.error.step", field="step")
        raw = str(input.get("iterations", 1)).strip()
        if not raw.isdigit() or not 1 <= int(raw) <= MAX_ITERATIONS:
            raise InvalidInput("dg2.error.iterations", field="iterations")
        self.iterations = int(raw)
        self.echo = {"f": str(input.get("f", "")), "x0": str(input.get("x0", "")), "y0": str(input.get("y0", "")), "step": str(input.get("step", "")), "iterations": self.iterations}

    def at(self, expr: Expr, point: Point) -> Rational:
        return expr.subs({self.symbols[0]: point[0], self.symbols[1]: point[1]}, simultaneous=True)

    def grad_at(self, point: Point) -> Point:
        return self.at(self.gradient[0], point), self.at(self.gradient[1], point)

    def move(self, point: Point) -> Point:
        g = self.grad_at(point)
        return point[0] - self.eta * g[0], point[1] - self.eta * g[1]

    def coordinate(self, axis: int, k: int) -> str:
        """LaTeX of a coordinate of the iterate `k`: `x_{2}`, or `x_1^{(2)}` when the variables are numbered."""
        symbol = self.symbols[axis]
        if len(symbol.name) == 1:
            return f"{symbol.name}_{{{k}}}"
        return f"{symbol.name[0]}_{{{symbol.name[1:]}}}^{{({k})}}"


def _iterates(problem: Problem) -> tuple[list[Point], str | None]:
    """The points M_0, M_1, …, and why the computation stopped before the number asked for, if it did."""
    points = [problem.start]
    for k in range(problem.iterations):
        current = points[-1]
        if k and any(max(abs(c.p), c.q) > TOO_LONG for c in current):
            return points, "long"
        points.append(problem.move(current))
        if points[-1] == current and k + 1 < problem.iterations:
            return points, "still"
    return points, None


# ---------- notation ----------


def _substituted(expr: Expr, symbols: tuple[Symbol, Symbol], point: Point) -> str:
    """A polynomial with the coordinates of a point written in place of its variables."""
    parts: list[tuple[bool, str]] = []
    for powers, coefficient in Poly(expr, *symbols).terms():
        if coefficient == 0:
            continue
        factors = [par(point[axis]) if power == 1 else rf"{_power_base(point[axis])}^{{{power}}}" for axis, power in enumerate(powers) if power]
        size = abs(coefficient)
        if size != 1 or not factors:
            factors.insert(0, to_latex(size))
        parts.append((coefficient < 0, r" \times ".join(factors)))
    if not parts:
        return "0"
    out = ("-" if parts[0][0] else "") + parts[0][1]
    for negative, body in parts[1:]:
        out += (" - " if negative else " + ") + body
    return out


def _power_base(number: Rational) -> str:
    return to_latex(number) if number.is_Integer and number >= 0 else rf"\left({to_latex(number)}\right)"


def _equal(*links: str) -> str:
    """A computation and its result, written once when they are the same."""
    return " = ".join(link for n, link in enumerate(links) if n == 0 or links[n - 1] != link)


def _decimal(numbers: tuple[Rational, ...], rounding: int, locale: str) -> tuple[str, list[str]] | None:
    """The decimal writings of some numbers and the sign that introduces them, or None when all are integers."""
    found = [decimal_latex(n, rounding, locale) for n in numbers]
    if not any(found):
        return None
    relation = "=" if all(d is None or d[1] for d in found) else APPROX
    return relation, [to_latex(n, locale) if d is None else d[0] for n, d in zip(numbers, found, strict=True)]


def _two_lines(exact: str, numbers: tuple[Rational, ...], rounding: int, locale: str, as_point: bool) -> str:
    """A table cell: the exact writing, and the decimal one underneath when it says something more."""
    decimal = _decimal(numbers, rounding, locale)
    if decimal is None:
        return exact
    relation, shown = decimal
    below = point_latex(shown) if as_point else shown[0]
    return rf"\begin{{array}}{{c}} {exact} \\ {relation} {below} \end{{array}}"


def _point_line(name: str, ids: list[str], point: Point, trace: Trace, rounding: int) -> str:
    out = rf"{name} = {point_latex([trace.ref(i) for i in ids])}"
    decimal = _decimal(point, rounding, trace.locale)
    if decimal:
        out += rf" {decimal[0]} {point_latex(decimal[1])}"
    return out


def _value_line(name: str, body: str, value: Rational, rounding: int, locale: str) -> str:
    out = f"{name} = {body}"
    decimal = _decimal((value,), rounding, locale)
    if decimal:
        out += f" {decimal[0]} {decimal[1][0]}"
    return out


# ---------- the explanation ----------


def _comparison(before: Rational, after: Rational) -> str:
    return "down" if after < before else "up" if after > before else "same"


def _function_value(step: Step, problem: Problem, k: int, point: Point, rounding: int) -> str:
    """Computes f(M_k) in the step; returns the id of the value."""
    value = problem.at(problem.f, point)
    computation = _equal(_substituted(problem.f, problem.symbols, point), to_latex(value))
    value_id = step.value(value, "descent_value", derivation=f"f{point_latex(point)} = {computation}")
    shown = _equal(_substituted(problem.f, problem.symbols, point), step.trace.ref(value_id))
    step.add(math(_value_line(f"f(M_{{{k}}})", shown, value, rounding, step.trace.locale), [value_id]))
    return value_id


def _explain_iteration(step: Step, problem: Problem, grad: derivees.Gradient, k: int, points: list[Point], ids: list, f_ids: list[str], rounding: int) -> None:
    """One iteration from M_{k-1} to M_k; appends the coordinates and the value of f of the new point."""
    trace = step.trace
    before, after = points[k - 1], points[k]
    step.concept("iteration-descente", "gradient", "pas-descente")

    step.add(paragraph("dg2.iter.gradient", point=tex(f"M_{{{k - 1}}}")))
    gradient_ids = derivees.gradient_at(step, grad, before)
    for axis, value_id in enumerate(gradient_ids):
        partial = derivees.partial_latex("f", problem.symbols[axis])
        computation = _equal(_substituted(problem.gradient[axis], problem.symbols, before), trace.values[value_id]["latex"])
        trace.values[value_id]["derivation"] = f"{partial}{point_latex(before)} = {computation}"

    step.add(paragraph("dg2.iter.move"))
    g = problem.grad_at(before)
    new_ids = []
    for axis in (0, 1):
        operation = rf"{to_latex(before[axis])} - {par(problem.eta)} \times {par(g[axis])}"
        derivation = rf"{problem.coordinate(axis, k)} = {problem.coordinate(axis, k - 1)} - \eta\, {derivees.partial_latex('f', problem.symbols[axis])}(M_{{{k - 1}}}) = {operation} = {to_latex(after[axis])}"
        new_ids.append(trace.value(after[axis], "descent_point", produced_by=step.id, derivation=derivation))
        step.add(math(rf"{problem.coordinate(axis, k)} = {operation} = {trace.ref(new_ids[axis])}", [new_ids[axis]]))
    ids.append(new_ids)
    step.add(math(_point_line(f"M_{{{k}}}", new_ids, after, trace, rounding), new_ids))

    step.add(paragraph("dg2.iter.values"))
    old = problem.at(problem.f, before)
    step.add(math(_value_line(f"f(M_{{{k - 1}}})", trace.ref(f_ids[k - 1]), old, rounding, trace.locale), [f_ids[k - 1]]))
    f_ids.append(_function_value(step, problem, k, after, rounding))
    way = _comparison(old, problem.at(problem.f, after))
    step.add(paragraph(f"dg2.compare.{way}", before=tex(f"f(M_{{{k - 1}}})"), after=tex(f"f(M_{{{k}}})")))
    if way == "up":
        step.add(callout("warning", "dg2.warning.up", eta=tex(rf"\eta = {to_latex(problem.eta, trace.locale)}")))


def _minimum(problem: Problem) -> tuple[Point, str] | None:
    """For a function of degree two, the only critical point and whether it is a minimum."""
    if problem.degree != 2:
        return None
    x, y = problem.symbols
    r, s, t = (differentiate(problem.f, *by) for by in ((x, x), (x, y), (y, y)))
    det = r * t - s**2
    if det == 0:
        return None
    b, c = (g.subs({x: 0, y: 0}) for g in problem.gradient)
    point = ((-b * t + c * s) / det, (-c * r + b * s) / det)
    return point, "minimum" if det > 0 and r + t > 0 else "other"


def _window(points: list[Point]) -> dict:
    """A square-ish part of the plane around the points, with room for the level curves."""
    spans = [max(p[axis] for p in points) - min(p[axis] for p in points) for axis in (0, 1)]
    size = max(*spans, Integer(1))
    out = {}
    for axis, name in ((0, "x"), (1, "y")):
        low = min(p[axis] for p in points)
        high = max(p[axis] for p in points)
        half = max(high - low, size * Rational(3, 5)) * Rational(4, 5)
        middle = (low + high) / 2
        # Bounds rounded to hundredths: screen geometry does not need long fractions.
        unit = size / 100
        out[name] = (floor((middle - half) / unit) * unit, ceiling((middle + half) / unit) * unit)
    return out


def _levels(values: list[Rational], grid: dict) -> list[float]:
    """The values of f at the first iterates, completed by a few levels spread over the window."""
    sampled = [v for v in grid["values"] if v is not None]
    low, high = min(sampled), max(sampled)
    wanted = [float(v) for v in values[:4]] + [low + (high - low) * t * t for t in (0.2, 0.4, 0.6, 0.85)]
    out: list[float] = []
    for level in wanted:
        if low < level < high and all(abs(level - other) > (high - low) / 200 for other in out):
            out.append(level)
    return sorted(out)


def _figure(problem: Problem, points: list[Point], f_ids: list[str], minimum: tuple[Point, str] | None, minimum_id: str | None) -> dict:
    marks = list(points)
    if minimum and minimum_id:
        spread = max(max(abs(p[0] - points[0][0]), abs(p[1] - points[0][1])) for p in [*points, minimum[0]])
        path = max(max(abs(p[0] - points[0][0]), abs(p[1] - points[0][1])) for p in points)
        if spread <= 4 * max(path, Integer(1)):
            marks.append(minimum[0])
        else:
            minimum_id = None
    window = _window(marks)
    grid = sample(problem.f, *problem.symbols, window)
    last = len(points) - 1
    drawn = []
    for k, point in enumerate(points):
        # Close iterates would hide each other's names: only the first ones and the last one are named.
        if k <= 2 or k == last:
            drawn.append({"x": point[0], "y": point[1], "role": "point", "label": f"M_{k}", "value": f_ids[k]})
        else:
            drawn.append({"x": point[0], "y": point[1], "role": "point"})
    if minimum and minimum_id:
        drawn.append({"x": minimum[0][0], "y": minimum[0][1], "role": "optimum", "label": "M*", "value": minimum_id})
    names = [s.name if len(s.name) == 1 else f"{s.name[0]}_{s.name[1:]}" for s in problem.symbols]
    return plot(
        "dg2.figure", window, names[0], names[1],
        contours=[{"grid": grid, "levels": _levels([problem.at(problem.f, p) for p in points], grid), "role": "level"}],
        arrows=[{"from": points[k - 1], "to": points[k], "role": "path"} for k in range(1, len(points)) if points[k - 1] != points[k]],
        points=drawn,
    )


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = Problem(input)
    locale = options.get("locale", "fr")
    rounding = int(options.get("rounding", 2))
    points, stopped = _iterates(problem)
    done = len(points) - 1
    trace = Trace(PAGE, problem.echo, locale)
    x, y = problem.symbols
    args = derivees.arguments(problem.symbols)
    eta = to_latex(problem.eta, locale)
    start = point_latex(problem.start)
    trace.intro = [
        paragraph("dg2.intro"),
        math(rf"f{args} = {to_latex(problem.f, locale)} \qquad M_{{0}} = {start} \qquad \eta = {eta}"),
    ]

    # 1. The gradient.
    gradient_phase = trace.phase("gradient", "dg2.phase.gradient")
    gradient_step = trace.step("dg2.gradient", gradient_phase)
    gradient_step.title = text("dg2.step.gradient")
    gradient_step.concept("descente-gradient", "fonction-objectif")
    grad = derivees.gradient(gradient_step, problem.f, problem.symbols)
    gradient_step.add(paragraph("dg2.rule"))
    gradient_step.add(math(r"M_{k+1} = M_{k} - \eta\, \nabla f(M_{k})"))

    # 2. The iterations.
    iterations_phase = trace.phase("iterations", "dg2.phase.iterations")
    first_id = gradient_step.value(problem.at(problem.f, problem.start), "descent_value", derivation=f"f{start} = {_equal(_substituted(problem.f, problem.symbols, problem.start), to_latex(problem.at(problem.f, problem.start)))}")
    f_ids = [first_id]
    start_ids = [trace.value(c, "descent_start") for c in problem.start]
    ids = [start_ids]
    gradient_step.add(paragraph("dg2.start", point=tex("M_{0}"), value=val(first_id)))
    iteration_steps = []
    for k in range(1, done + 1):
        step = trace.step("dg2.iteration", iterations_phase)
        step.title = text("dg2.step.iteration", k=plain(k), before=tex(f"M_{{{k - 1}}}"), after=tex(f"M_{{{k}}}"))
        iteration_steps.append(step)
        if k < 3:
            _explain_iteration(step, problem, grad, k, points, ids, f_ids, rounding)
        else:
            step.concept("iteration-descente")
            child = step.child("dg2.detail")
            child.title = text("dg2.step.detail")
            child.collapsed = True
            _explain_iteration(child, problem, grad, k, points, ids, f_ids, rounding)
            way = _comparison(problem.at(problem.f, points[k - 1]), problem.at(problem.f, points[k]))
            step.add(math(_point_line(f"M_{{{k}}}", ids[k], points[k], trace, rounding), ids[k]))
            step.add(math(_value_line(f"f(M_{{{k}}})", trace.ref(f_ids[k]), problem.at(problem.f, points[k]), rounding, locale), [f_ids[k]]))
            step.add(paragraph(f"dg2.compare.{way}", before=tex(f"f(M_{{{k - 1}}})"), after=tex(f"f(M_{{{k}}})")))
            if way == "up":
                step.add(callout("warning", "dg2.warning.up", eta=tex(rf"\eta = {eta}")))
    if stopped:
        iteration_steps[-1].add(callout("remark", f"dg2.stopped.{stopped}", count=plain(done)))

    # 3. The table and the drawing.
    summary_phase = trace.phase("summary", "dg2.phase.summary")
    table_step = trace.step("dg2.table", summary_phase)
    table_step.title = text("dg2.step.table")
    table_step.concept("iteration-descente", "gradient")
    rows = []
    for k, point in enumerate(points):
        g = problem.grad_at(point)
        g_ids = [table_step.value(c, "partial_at", derivation=_equal(f"{derivees.partial_latex('f', problem.symbols[axis])}{point_latex(point)}", to_latex(c))) for axis, c in enumerate(g)]
        value = problem.at(problem.f, point)
        rows.append([
            cell(str(k)),
            cell(_two_lines(point_latex([trace.ref(i) for i in ids[k]]), point, rounding, locale, True)),
            cell(_two_lines(point_latex([trace.ref(i) for i in g_ids]), g, rounding, locale, True)),
            cell(_two_lines(trace.ref(f_ids[k]), (value,), rounding, locale, False)),
        ])
    head = [cell("k"), cell(rf"\left({problem.coordinate(0, 'k')} \,;\, {problem.coordinate(1, 'k')}\right)"), cell(r"\nabla f"), cell("f")]
    table_step.add(table(head, rows, [{"row": done, "role": "result"}]))

    minimum = _minimum(problem)
    minimum_id = None
    if minimum and minimum[1] == "minimum":
        value = problem.at(problem.f, minimum[0])
        minimum_id = table_step.value(value, "descent_value", derivation=f"f{point_latex(minimum[0])} = {to_latex(value)}")
    table_step.add(paragraph("dg2.figure.intro"))
    table_step.add(_figure(problem, points, f_ids, minimum, minimum_id))
    if minimum_id:
        table_step.add(callout("remark", "dg2.minimum", point=tex(point_latex(minimum[0])), value=val(minimum_id)))
    elif minimum:
        table_step.add(callout("remark", "dg2.not_minimum", point=tex(point_latex(minimum[0]))))

    # Conclusion.
    last = points[-1]
    last_value = problem.at(problem.f, last)
    overall = _comparison(problem.at(problem.f, problem.start), last_value)
    conclusion_key = "dg2.conclusion.one" if done == 1 else "dg2.conclusion.many"
    trace.conclusion = [result(
        conclusion_key, tone="rejected" if overall == "up" else "result",
        count=plain(done), point=tex(rf"M_{{{done}}} = {point_latex([trace.ref(i) for i in ids[done]])}"), value=val(f_ids[done]), start=val(f_ids[0]),
    ), paragraph(f"dg2.conclusion.{overall}")]
    decimals = _decimal((*last, last_value), rounding, locale)
    if decimals:
        relation, shown = decimals
        trace.conclusion.append(paragraph("dg2.conclusion.decimal", point=tex(rf"M_{{{done}}} {relation} {point_latex(shown[:2])}"), value=tex(f"f(M_{{{done}}}) {relation} {shown[2]}")))

    trace.summary = {
        "variables": [x.name, y.name],
        "iterations": done,
        "stopped": stopped,
        "points": [[srepr(c) for c in p] for p in points],
        "values": [srepr(problem.at(problem.f, p)) for p in points],
        "minimum": [srepr(c) for c in minimum[0]] if minimum_id else None,
    }

    # Checkpoints: the first iteration.
    first = iteration_steps[0]
    trace.questions = [
        {
            "id": "gradient", "kind": "dg2.gradient", "stepId": first.id, "answerType": "expressions", "decomposes": False,
            "prompt": text("dg2.q.gradient", point=tex(rf"M_{{0}} = {start}")),
            "options": [{"id": "x", "key": "dg2.q.gradient.first"}, {"id": "y", "key": "dg2.q.gradient.second"}],
        },
        {
            "id": "point", "kind": "dg2.point", "stepId": first.id, "answerType": "expressions", "decomposes": False,
            "prompt": text("dg2.q.point", eta=tex(rf"\eta = {eta}")),
            "options": [{"id": "x", "latex": problem.coordinate(0, 1)}, {"id": "y", "latex": problem.coordinate(1, 1)}],
        },
        {"id": "value", "kind": "dg2.value", "stepId": first.id, "answerType": "number", "decomposes": False, "prompt": text("dg2.q.value", name=tex("f(M_{1})"))},
        {
            "id": "decrease", "kind": "dg2.decrease", "stepId": first.id, "answerType": "choice", "decomposes": False,
            "prompt": text("dg2.q.decrease", before=tex("f(M_{0})"), after=tex("f(M_{1})")),
            "options": [{"id": way, "key": f"dg2.choice.{way}"} for way in ("down", "up", "same")],
        },
    ]
    return trace.to_dict()


# ---------- practice ----------


def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    if wrong:
        out["wrong"] = wrong
    return out


def _pair(answer: dict) -> Point:
    typed = answer.get("values", {}) or {}
    return tuple(parse_number(str(typed.get(key, "")), field=f"values.{key}") for key in ("x", "y"))  # type: ignore[return-value]


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer about the first iteration from the starting point of `context`."""
    problem = Problem(context)
    start = problem.start
    gradient = problem.grad_at(start)
    point = problem.move(start)

    if kind in ("dg2.gradient", "dg2.point"):
        given = _pair(answer)
        expected = gradient if kind == "dg2.gradient" else point
        wrong = [key for key, a, b in zip(("x", "y"), given, expected, strict=True) if a != b]
        if not wrong:
            return _verdict("correct")
        if kind == "dg2.gradient":
            return _verdict("incorrect", "dg2.check.gradient", wrong)
        if given == (start[0] + problem.eta * gradient[0], start[1] + problem.eta * gradient[1]):
            return _verdict("incorrect", "dg2.check.point.sign", wrong)
        if given == (start[0] - gradient[0], start[1] - gradient[1]):
            return _verdict("incorrect", "dg2.check.point.no_step", wrong)
        return _verdict("incorrect", "dg2.check.point", wrong)

    if kind == "dg2.value":
        given_value = parse_number(str(answer.get("value", "")), field="value")
        if given_value == problem.at(problem.f, point):
            return _verdict("correct")
        return _verdict("incorrect", "dg2.check.value.start" if given_value == problem.at(problem.f, start) else "dg2.check.value")

    if kind == "dg2.decrease":
        choice = str(answer.get("choice", ""))
        if not choice:
            raise InvalidInput("dg2.check.no_choice", field="choice")
        expected_way = _comparison(problem.at(problem.f, start), problem.at(problem.f, point))
        return _verdict("correct") if choice == expected_way else _verdict("incorrect", "dg2.check.decrease")

    raise InvalidInput("dg2.check.unknown", field="kind")


# ---------- new exercises ----------


def _text(terms: list[tuple[int, str]]) -> str:
    out = ""
    for coefficient, body in terms:
        if not coefficient:
            continue
        size = abs(coefficient)
        written = body if size == 1 else f"{size}{body}"
        if out:
            out += f" {'-' if coefficient < 0 else '+'} {written}"
        else:
            out = f"-{written}" if coefficient < 0 else written
    return out


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """A convex quadratic with integer coefficients and starting point, and a usual step."""
    rng = random.Random(seed)
    while True:
        a, b = rng.randint(1, 3), rng.randint(1, 3)
        c = 0 if level <= 1 else rng.choice((-2, -1, 1, 2))
        if 4 * a * b <= c * c:
            continue
        exercise = {
            "f": _text([(a, "x^2"), (b, "y^2"), (c, "x*y"), (rng.randint(-6, 6), "x"), (rng.randint(-6, 6), "y")]),
            "x0": str(rng.randint(-3, 3)),
            "y0": str(rng.randint(-3, 3)),
            "step": rng.choice(("0,1", "0,2", "0,25") if level <= 2 else ("0,1", "0,2", "0,25", "0,5")),
            "iterations": 2 if level >= 3 else 1,
        }
        problem = Problem(exercise)
        if 0 in problem.grad_at(problem.start):
            continue
        points, _ = _iterates(problem)
        if any(abs(c) > 20 for p in points for c in p):
            continue
        if level <= 2 and problem.at(problem.f, points[1]) >= problem.at(problem.f, points[0]):
            continue
        return exercise

"""Descente de gradient (SPEC §11.3, §12.2): the descent in one variable with its table and its
comparison with the analytic minimum, Newton's method with its tangents, and the descent in two
variables, which is the one of the second-year page (`optimisation/descente_gradient_2d`).

Functions of one variable are polynomials or quotients of polynomials with rational coefficients:
every iterate then stays an exact fraction.
"""

from __future__ import annotations

import itertools
import random
from dataclasses import dataclass

from sympy import Expr, Poly, Rational, Symbol, diff, expand, factor, fraction, srepr, together

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import derivation
from ...methods.decimales import Decimals, grade
from ...methods.etude import shown, window
from ...methods.fonctions import Unsupported, X, domain, number, parse_function, sample_curve, zeros
from ...methods.reponses import verdict, written
from ...parsing import parse_number
from ...printing import to_latex
from ...trace.figures import cell, plot, table
from ...trace.model import Trace, callout, math, paragraph, result, tex, text, val
from ..optimisation import descente_gradient_2d

PAGE = "descente-gradient"
TASKS = ("one", "newton", "two")
MAX_ITERATIONS = 10
TOO_LONG = 10**60


@dataclass
class Problem:
    task: str
    f: Expr
    derivative: Expr
    start: Rational
    step: Rational | None
    iterations: int
    points: list[Rational]
    stopped: str | None  # why fewer iterations than asked: "long" | "still" | "undefined" | "flat"
    echo: dict


def _value(expr: Expr, at: Rational) -> Rational | None:
    top, bottom = fraction(together(expr))
    below = bottom.subs(X, at)
    return None if below == 0 else Rational(top.subs(X, at), below)


def _parse(input: dict) -> Problem:
    task = input.get("task", "one")
    f = parse_function(str(input.get("f", "")), field="f")
    if not f.has(X):
        raise InvalidInput("fn.error.constant", field="f")
    top, bottom = fraction(together(f))
    if not all(p.is_polynomial(X) and all(c.is_Rational for c in Poly(p, X).coeffs()) for p in (top, bottom)):
        raise InvalidInput("dsg.error.rational", field="f")
    if max(Poly(top, X).degree(), Poly(bottom, X).degree()) > 6:
        raise InvalidInput("dsg.error.degree", field="f")
    start = parse_number(str(input.get("x0", "")), field="x0")
    iterations = int(input.get("iterations", 3))
    limit_ = 6 if task == "newton" else MAX_ITERATIONS
    if not 1 <= iterations <= limit_:
        raise InvalidInput("dsg.error.iterations", field="iterations", params={"max": str(limit_)})
    step = None
    if task == "one":
        step = parse_number(str(input.get("step", "")), field="step")
        if step <= 0:
            raise InvalidInput("dsg.error.step", field="step")
    derivative = diff(f, X)
    if _value(f, start) is None:
        raise InvalidInput("dsg.error.undefined_start", field="x0")
    points, stopped = [start], None
    for k in range(iterations):
        current = points[-1]
        if k and max(abs(current.p), current.q) > TOO_LONG:
            stopped = "long"
            break
        slope = _value(derivative, current)
        if task == "one":
            following = None if slope is None else current - step * slope
        else:
            image = _value(f, current)
            if slope == 0 and image != 0:
                stopped = "flat"
                break
            following = current if image == 0 else None if slope is None or image is None else current - image / slope
        if following is None or _value(f, following) is None:
            stopped = "undefined"
            break
        points.append(following)
        if following == current and k + 1 < iterations:
            stopped = "still"
            break
    echo = {"task": task, "f": str(input.get("f", "")), "x0": str(input.get("x0", "")), "step": str(input.get("step", "")), "iterations": iterations}
    return Problem(task, f, derivative, start, step, iterations, points, stopped, echo)


def _minimisers(problem: Problem) -> list[Expr]:
    """The abscissas where `f'` changes from negative to positive."""
    try:
        roots = zeros(problem.derivative, X)
    except Unsupported:
        return []
    second = diff(problem.derivative, X)
    return [r for r in roots if second.subs(X, r).evalf() > 0]


def _convergence(problem: Problem) -> str:
    """What the computed points show: `converges`, `diverges` or `oscillates`."""
    values = [_value(problem.f, p) for p in problem.points]
    slopes = [abs(_value(problem.derivative, p) or 0) for p in problem.points]
    if len(values) < 2 or values[-1] == values[-2] and problem.points[-1] == problem.points[-2]:
        return "converges"
    if all(b <= a for a, b in itertools.pairwise(values)) and slopes[-1] <= slopes[0]:
        return "converges"
    if slopes[-1] < slopes[0] and values[-1] < values[0]:
        return "converges"
    return "oscillates" if slopes[-1] == slopes[0] else "diverges"


def _figure(problem: Problem, values: list[str]) -> dict | None:
    try:
        on = domain(problem.f, X)
        marks = [p for p in problem.points if abs(p) < 1000] or [problem.start]
        heights = [v for v in (_value(problem.f, p) for p in marks) if abs(v) < 10**6]
        view = window(problem.f, on, marks, heights)
        curves = [{"branches": sample_curve(problem.f, on, view), "role": "main", "latex": "y = f(x)"}]
    except Exception:  # noqa: BLE001 - a drawing is a complement
        return None
    inside = lambda p: view["x"][0] <= float(p) <= view["x"][1]
    points, lines, arrows = [], [], []
    for k, p in enumerate(problem.points):
        image = _value(problem.f, p)
        if not inside(p):
            continue
        points.append({"x": float(p), "y": float(image), "role": "point", "label": f"M_{k}", "value": values[k]})
        if problem.task == "newton" and k < len(problem.points) - 1:
            slope = _value(problem.derivative, p)
            lines.append({"a": -float(slope), "b": 1, "c": float(image - slope * p), "role": "tangent"})
    if problem.task == "one":
        arrows = [{"from": (a["x"], a["y"]), "to": (b["x"], b["y"]), "role": "path"} for a, b in itertools.pairwise(points)]
    return plot("dsg.figure", view, "x", "y", curves=curves, points=points, lines=lines[:4], arrows=arrows)


def _explain(trace: Trace, problem: Problem, dec: Decimals) -> None:
    newton = problem.task == "newton"
    f_latex = to_latex(problem.f, trace.locale)
    trace.intro = [paragraph("dsg.intro.newton" if newton else "dsg.intro.one"), math(f"f(x) = {f_latex}")]
    derivative_phase = trace.phase("derivative", "dsg.phase.derivative")
    step = trace.step("dsg.derivative", derivative_phase)
    step.title = text("dsg.step.derivative")
    step.concept("derivee")
    derivation.explain(step, problem.f, X, "f")

    if not newton:
        analytic = trace.step("dsg.analytic", derivative_phase)
        analytic.title = text("dsg.step.analytic")
        analytic.concept("extremum-local")
        analytic.add(paragraph("dsg.analytic.intro"), math(f"f'(x) = {to_latex(factor(problem.derivative), trace.locale)} = 0"))
        minimisers = _minimisers(problem)
        if minimisers:
            ids = [analytic.value(m, "dsg_minimiser", derivation=rf"f'(x) = 0 \Longleftrightarrow x = {shown(m)[0]}", latex=shown(m)[0]) for m in minimisers]
            analytic.add(paragraph("dsg.analytic.minimum"), math(r" \qquad ".join(rf"x_{{\min}} = {trace.ref(i)}" for i in ids), ids))
        else:
            analytic.add(paragraph("dsg.analytic.none"))

    iteration_phase = trace.phase("iterations", "dsg.phase.iterations")
    rule_step = trace.step("dsg.rule", iteration_phase)
    rule_step.title = text("dsg.step.rule.newton" if newton else "dsg.step.rule.one")
    rule_step.concept(*(("methode-newton", "tangente") if newton else ("descente-gradient", "pas-descente")))
    if newton:
        rule_step.add(paragraph("dsg.rule.newton"), math(r"x_{n+1} = x_n - \dfrac{f(x_n)}{f'(x_n)}"))
    else:
        rule_step.add(paragraph("dsg.rule.one", step=tex(dec.exact(problem.step))), math(r"a_{k+1} = a_k - \delta\, f'(a_k)"))
    letter = "x" if newton else "a"

    def start_value(owner, k: int, value: Rational, derivation: str | None) -> str:
        return dec.value(owner, value, "dsg_iterate", derivation=derivation)

    ids = [start_value(trace, 0, problem.start, None)]
    images, slopes = [], []
    for k, current in enumerate(problem.points):
        image, slope = _value(problem.f, current), _value(problem.derivative, current)
        images.append(dec.value(rule_step, image, "dsg_image", rf"f({letter}_{{{k}}}) {dec.tail(image)}"))
        slopes.append(None if slope is None else dec.value(rule_step, slope, "dsg_slope", rf"f'({letter}_{{{k}}}) {dec.tail(slope)}"))
    for k in range(len(problem.points) - 1):
        current, following = problem.points[k], problem.points[k + 1]
        child = trace.step("dsg.iteration", iteration_phase)
        child.title = text("dsg.step.iteration", name=tex(f"{letter}_{{{k + 1}}}"))
        child.concept("iteration-descente" if not newton else "methode-newton")
        image, slope = _value(problem.f, current), _value(problem.derivative, current)
        point = tex(f"{letter}_{{{k}}}")
        if newton:
            child.add(paragraph("dsg.iteration.values", point=point), math(rf"f({letter}_{{{k}}}) = {trace.ref(images[k])}, \quad f'({letter}_{{{k}}}) = {trace.ref(slopes[k])}", [images[k], slopes[k]]))
        else:
            child.add(paragraph("dsg.iteration.slope", point=point), math(rf"f'({letter}_{{{k}}}) = {trace.ref(slopes[k])}", [slopes[k]]))
        if newton:
            operation = rf"{dec.exact(current)} - \dfrac{{{dec.exact(image)}}}{{{dec.exact(slope)}}}" if image else dec.exact(current)
        else:
            operation = rf"{dec.exact(current)} - {dec.exact(problem.step)} \times \left({dec.exact(slope)}\right)"
        value_id = start_value(child, k + 1, following, rf"{letter}_{{{k + 1}}} = {operation} {dec.tail(following)}")
        ids.append(value_id)
        child.add(math(rf"{letter}_{{{k + 1}}} = {operation} {dec.shown(trace, value_id)}", [value_id]))

    summary_step = trace.step("dsg.table", iteration_phase)
    summary_step.title = text("dsg.step.table")
    index = "n" if newton else "k"
    head = [cell(index), cell(f"{letter}_{index}"), cell(f"f({letter}_{index})"), cell(f"f'({letter}_{index})")]
    rows = [[cell(str(k)), cell(trace.ref(ids[k])), cell(trace.ref(images[k])), cell(trace.ref(slopes[k]) if slopes[k] else "-")] for k in range(len(problem.points))]
    summary_step.add(table(head, rows))
    if problem.stopped:
        summary_step.add(callout("remark", f"dsg.stopped.{problem.stopped}"))

    comment = trace.step("dsg.comment", iteration_phase)
    comment.title = text("dsg.step.comment")
    last = ids[len(problem.points) - 1]
    name = tex(f"{letter}_{{{len(problem.points) - 1}}}")
    if newton:
        comment.concept("methode-newton")
        try:
            roots = zeros(problem.f, X)
        except Unsupported:
            roots = []
        if roots:
            nearest = min(roots, key=lambda r: abs(number(r) - float(problem.points[-1])))
            gap = abs(number(nearest) - float(problem.points[-1]))
            comment.add(paragraph("dsg.newton.root", root=tex(shown(nearest)[0])), math(rf"{shown(nearest)[0]} \approx {dec.rounded(nearest)[0]}"))
            comment.add(paragraph("dsg.newton.close" if gap < 0.01 else "dsg.newton.far", name=name))
        else:
            comment.add(callout("warning", "dsg.newton.no_root"))
        trace.conclusion = [result("dsg.conclusion.newton", name=name, value=val(last))]
    else:
        way = _convergence(problem)
        comment.concept("descente-gradient", "convergence")
        comment.add(paragraph(f"dsg.comment.{way}"))
        poly = problem.f.as_poly(X)
        if poly is not None and poly.degree() == 2 and poly.LC() > 0:
            ratio = 1 - 2 * poly.LC() * problem.step
            limit_step = 1 / poly.LC()
            best = -poly.coeff_monomial(X) / (2 * poly.LC())
            comment.add(paragraph("dsg.quadratic.intro"))
            comment.add(math(rf"a_{{k+1}} - {dec.exact(best)} = {dec.exact(ratio)} \times \left(a_k - {dec.exact(best)}\right)"))
            comment.add(paragraph("dsg.quadratic.condition", bound=tex(f"0 < \\delta < {dec.exact(limit_step)}")))
        else:
            comment.add(callout("tip", "dsg.comment.step"))
        trace.conclusion = [result("dsg.conclusion.one", name=name, value=val(last), image=val(images[-1]))]
        comment.add(paragraph(f"dsg.verdict.{way}"))
    drawing = _figure(problem, ids)
    if drawing:
        comment.add(drawing)

    trace.questions.append({"id": "rule", "kind": "dsg.rule", "stepId": rule_step.id, "answerType": "choice", "decomposes": False, "prompt": text("dsg.q.rule"),
                            "options": [{"id": k, "key": f"dsg.choice.{'newton' if newton else 'one'}.{k}"} for k in ("right", "plus", "other")]})
    for k in range(1, min(len(problem.points), 3)):
        step_id = next(s.id for s in trace.steps if s.kind == "dsg.iteration" and s.title["params"]["name"]["latex"] == f"{letter}_{{{k}}}")
        trace.questions.append({"id": f"x{k}", "kind": f"dsg.x{k}", "stepId": step_id, "answerType": "number", "decomposes": False,
                                "prompt": text("dsg.q.iterate", name=tex(f"{letter}_{{{k}}}"))})
    if not newton:
        trace.questions.append({"id": "comment", "kind": "dsg.comment", "stepId": comment.id, "answerType": "choice", "decomposes": False, "prompt": text("dsg.q.comment"),
                                "options": [{"id": k, "key": f"dsg.choice.way.{k}"} for k in ("converges", "oscillates", "diverges")]})
    trace.summary = {"task": problem.task, "points": [srepr(p) for p in problem.points], "stopped": problem.stopped}


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    task = input.get("task", "one")
    if task not in TASKS:
        raise InvalidInput("dsg.error.task", field="task")
    if task == "two":
        trace = descente_gradient_2d.solve(input, options)
        return {**trace, "page": PAGE, "input": input}
    problem = _parse(input)
    trace = Trace(PAGE, problem.echo, options.get("locale", "fr"))
    _explain(trace, problem, Decimals(options))
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    if kind.startswith("dg2."):
        return descente_gradient_2d.check(kind, answer, context)
    problem = _parse(context)
    choice = str(answer.get("choice", ""))
    if kind in ("dsg.rule", "dsg.comment"):
        if not choice:
            raise InvalidInput("an.error.no_choice", field="choice")
        if kind == "dsg.rule":
            return verdict("correct") if choice == "right" else verdict("incorrect", "dsg.check.rule")
        return verdict("correct") if choice == _convergence(problem) else verdict("incorrect", "dsg.check.comment")
    if kind in ("dsg.x1", "dsg.x2"):
        expected = problem.points[int(kind[-1])]
        outcome, _ = grade(Decimals(context.get("options")), {"value": answer.get("value", "")}, {"value": expected}, final=False, field="values")
        if outcome == "correct":
            return verdict("correct")
        if outcome == "valid-alternative":
            return verdict("valid-alternative", "dsg.check.rounded")
        return verdict("incorrect", "dsg.check.iterate")
    raise InvalidInput("an.error.question", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """A quadratic for the descent (levels 1 and 2), a quartic at level 3; a square root for Newton.

    The same exercise carries what each task needs; `f2` is the function of two variables."""
    rng = random.Random(f"{PAGE}-{level}-{seed}")
    x = Symbol("x")
    two = descente_gradient_2d.generate(level, rng.randrange(10**6))
    p = rng.randint(-4, 4)
    f = written(expand((x - p) ** 2 + rng.randint(-4, 6))) if level <= 1 else written(expand(rng.randint(2, 3) * x**2 - 4 * p * x + rng.randint(-5, 5)))
    if level >= 3:
        f = written(x**4 - 8 * x**2 + rng.randint(-3, 3) * x + 2)
    start = p + rng.choice((-3, -2, 2, 3)) if level < 3 else rng.choice((-1, 1, 3))
    step = "0,1" if level >= 2 else rng.choice(("0,1", "0,2", "0,25"))
    if level >= 3:
        step = "0,02"
    square = rng.choice((2, 3, 5, 7, 10, 11))
    return {"f": f, "x0": str(start), "step": step, "iterations": 3, "newton": {"f": f"x^2 - {square}", "x0": str(int(square**0.5) + 1), "iterations": 3}, "two": two}

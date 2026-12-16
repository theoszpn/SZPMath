"""Fonctions de plusieurs variables (SPEC §12.2): domain, partial derivatives, gradient at a point,
level curve through the point, tangent plane and linear approximation.

A surface is shown by its level curves; no block draws a surface.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Expr, Pow, Rational, S, Symbol, diff, expand, log, sqrt, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import derivees
from ...methods.etude import APPROX
from ...methods.reponses import real_number, same, typed, verdict, written
from ...parsing import parse_expression
from ...printing import point_latex, to_latex
from ...trace.figures import plot, sample
from ...trace.model import Step, Trace, math, paragraph, result, tex, text, val

PAGE = "plusieurs-variables"
NAMES = ("x", "y", "z")


@dataclass
class Problem:
    f: Expr
    variables: tuple[Symbol, ...]
    point: tuple[Expr, ...] | None
    echo: dict


def _parse(input: dict) -> Problem:
    count = int(input.get("count", 2))
    if count not in (2, 3):
        raise InvalidInput("pv.error.count", field="count")
    variables = tuple(Symbol(n, real=True) for n in NAMES[:count])
    f = parse_expression(str(input.get("f", "")), field="f", names={v.name: v for v in variables})
    if len(f.free_symbols) < 2:
        raise InvalidInput("pv.error.variables", field="f")
    raw = [str(input.get(key, "") or "").strip() for key in ("a", "b", "c")[:count]]
    point = None
    if any(raw):
        point = tuple(real_number(value, key) for value, key in zip(raw, ("a", "b", "c"), strict=False))
    return Problem(f, variables, point, {"count": count, "f": str(input.get("f", ""))})


def _conditions(f: Expr) -> list[tuple[Expr, str]]:
    """What the function needs to exist: a logarithm, a square root, a denominator."""
    out: list[tuple[Expr, str]] = []

    def walk(node: Expr) -> None:
        if isinstance(node, log) and node.args[0].free_symbols:
            out.append((node.args[0], ">"))
        if isinstance(node, Pow) and node.base.free_symbols and node.exp.is_Rational:
            if not node.exp.is_Integer and node.exp.q % 2 == 0:
                out.append((node.base, ">" if node.exp < 0 else r"\ge"))
            elif node.exp < 0:
                out.append((node.base, r"\neq"))
        for child in node.args:
            walk(child)

    walk(f)
    return list(dict.fromkeys(out))


def _value(expr: Expr, problem: Problem) -> Expr:
    value = expr.subs(dict(zip(problem.variables, problem.point, strict=True)))
    if value.has(S.NaN, S.ComplexInfinity, S.Infinity, S.NegativeInfinity) or value.is_extended_real is False:
        raise InvalidInput("pv.error.point", field="a")
    return value


def _check_point(problem: Problem) -> None:
    at = dict(zip(problem.variables, problem.point, strict=True))
    for expr, relation in _conditions(problem.f):
        value = expr.subs(at).evalf()
        ok = value != 0 if relation == r"\neq" else value > 0 if relation == ">" else value >= 0
        if not ok:
            raise InvalidInput("pv.error.point", field="a")
    _value(problem.f, problem)


def _shifted(variable: Symbol, at: Expr) -> str:
    if at == 0:
        return to_latex(variable)
    return rf"\left({to_latex(variable - at)}\right)"


def _affine(value: Expr, slopes: list[Expr], problem: Problem) -> str:
    """`f(a) + f'_x (x − a) + …`, left unexpanded as the course writes it."""
    parts = [to_latex(value)] if value != 0 else []
    for v, a, slope in zip(problem.variables, problem.point, slopes, strict=True):
        if slope == 0:
            continue
        factor_ = "" if abs(slope) == 1 else to_latex(abs(slope))
        if slope.is_Add:
            factor_ = rf"\left({to_latex(slope)}\right)"
        sign = "-" if slope.could_extract_minus_sign() and not slope.is_Add else "+"
        parts.append(f"{sign} {factor_}{_shifted(v, a)}" if parts else f"{'-' if sign == '-' else ''}{factor_}{_shifted(v, a)}")
    return " ".join(parts) or "0"


def _level_shape(step: Step, problem: Problem, level: Expr) -> None:
    """Names the level curve when it is a line or a circle."""
    x, y = problem.variables
    poly = (problem.f - level).as_poly(x, y)
    if poly is None:
        return
    if poly.total_degree() == 1:
        step.add(paragraph("pv.level.line"))
        return
    if poly.total_degree() != 2:
        return
    a, b, c = (poly.coeff_monomial(m) for m in (x**2, x * y, y**2))
    if b != 0 or a != c or a == 0:
        return
    d, e, f = (poly.coeff_monomial(m) for m in (x, y, S.One))
    cx, cy = -d / (2 * a), -e / (2 * a)
    square = cx**2 + cy**2 - f / a
    if square > 0:
        step.add(math(rf"{_shifted(x, cx)}^2 + {_shifted(y, cy)}^2 = {to_latex(square)}"))
        step.add(paragraph("pv.level.circle", centre=tex(point_latex((cx, cy))), radius=tex(to_latex(sqrt(square)))))


def _figure(problem: Problem, level: Expr, gradient: list[Expr]) -> dict | None:
    x, y = problem.variables
    a, b = (float(v.evalf()) for v in problem.point)
    half = max(3.0, abs(a) * 1.4, abs(b) * 1.4)
    window = {"x": (Rational(round((a - half) * 100), 100), Rational(round((a + half) * 100), 100)),
              "y": (Rational(round((b - half) * 100), 100), Rational(round((b + half) * 100), 100))}
    try:
        grid = sample(problem.f, x, y, window)
    except Exception:  # noqa: BLE001 - a drawing is a complement
        return None
    known = sorted(v for v in grid["values"] if v is not None)
    if not known:
        return None
    levels = sorted({float(f"{known[int(q * (len(known) - 1))]:.6g}") for q in (0.05, 0.2, 0.4, 0.65, 0.9)})
    through = float(level.evalf())
    contours = [{"grid": grid, "levels": [v for v in levels if abs(v - through) > 1e-6], "role": "level"}, {"grid": grid, "levels": [through], "role": "constraint"}]
    gx, gy = (float(g.evalf()) for g in gradient)
    size = (gx**2 + gy**2) ** 0.5
    arrows = []
    if size:
        # Drawn shorter than itself when it would leave the window; only its direction is read.
        scale = min(1.0, half * 0.6 / size)
        arrows.append({"from": (a, b), "to": (a + gx * scale, b + gy * scale), "role": "gradient"})
    return plot("pv.figure", window, "x", "y", contours=contours, arrows=arrows, points=[{"x": a, "y": b, "role": "optimum", "label": "A"}])


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    if problem.point is not None:
        _check_point(problem)
    variables, f = problem.variables, problem.f
    args = derivees.arguments(variables)
    trace = Trace(PAGE, input, options.get("locale", "fr"))
    trace.intro = [paragraph("pv.intro"), math(rf"f{args} = {to_latex(f)}")]

    domain_phase = trace.phase("domain", "pv.phase.domain")
    step = trace.step("pv.domain", domain_phase)
    step.title = text("pv.step.domain")
    step.concept("domaine-definition")
    needed = _conditions(f)
    space = rf"\mathbb{{R}}^{{{len(variables)}}}"
    if needed:
        written_ = r" \ \text{ et }\  ".join(f"{to_latex(e)} {r} 0" for e, r in needed).replace(r"\text{ et }", r",")
        step.add(paragraph("pv.domain.conditions"))
        step.add(math(rf"D_f = \left\{{ {args} \in {space} \mid {written_} \right\}}"))
    else:
        step.add(paragraph("pv.domain.all"), math(rf"D_f = {space}"))

    derivative_phase = trace.phase("derivatives", "pv.phase.derivatives")
    partials = trace.step("pv.partials", derivative_phase)
    partials.title = text("pv.step.partials")
    grad = derivees.gradient(partials, f, variables)
    trace.questions.append({"id": "partials", "kind": "pv.partials", "stepId": partials.id, "answerType": "expressions", "decomposes": False, "prompt": text("pv.q.partials"),
                            "options": [{"id": v.name, "latex": f"f'_{{{v.name}}}"} for v in variables]})
    summary = {"status": "ok", "partials": [srepr(d) for d in grad.exprs]}
    trace.conclusion = [result("pv.conclusion.gradient", value=tex(rf"\nabla f{args} = {point_latex([to_latex(d) for d in grad.exprs])}"))]

    if problem.point is not None:
        _at_point(trace, problem, grad, summary)
    trace.summary = summary
    return trace.to_dict()


def _at_point(trace: Trace, problem: Problem, grad: derivees.Gradient, summary: dict) -> None:
    variables = problem.variables
    args = derivees.arguments(variables)
    point = problem.point
    at = point_latex(point)
    phase = trace.phase("point", "pv.phase.point")

    step = trace.step("pv.gradient_at", phase)
    step.title = text("pv.step.gradient_at", point=tex(f"A{at}"))
    step.concept("gradient")
    image = _value(problem.f, problem)
    slopes = [_value(d, problem) for d in grad.exprs]
    image_id = step.value(image, "pv_image", derivation=rf"f{at} = {to_latex(image)}")
    step.add(math(rf"f{at} = {trace.ref(image_id)}", [image_id]))
    ids = derivees.gradient_at(step, grad, point)
    step.add(paragraph("pv.gradient.meaning"))
    summary.update(image=srepr(image), gradient=[srepr(s) for s in slopes])
    trace.conclusion.append(result("pv.conclusion.gradient_at", value=tex(rf"\nabla f{at} = {point_latex([to_latex(s) for s in slopes])}")))
    trace.questions.append({"id": "gradient", "kind": "pv.gradient", "stepId": step.id, "answerType": "expressions", "decomposes": False, "prompt": text("pv.q.gradient", point=tex(at)),
                            "options": [{"id": v.name, "latex": f"f'_{{{v.name}}}{at}"} for v in variables]})

    if len(variables) == 2:
        level = trace.step("pv.level", phase)
        level.title = text("pv.step.level")
        level.concept("ligne-de-niveau")
        level.add(paragraph("pv.level.intro"))
        level.add(math(rf"{to_latex(problem.f)} = {trace.ref(image_id)}", [image_id]))
        _level_shape(level, problem, image)
        level.add(paragraph("pv.level.orthogonal"))
        drawing = _figure(problem, image, slopes)
        if drawing:
            level.add(drawing)

    plane = trace.step("pv.plane", phase)
    plane.title = text("pv.step.plane" if len(variables) == 2 else "pv.step.linear")
    plane.concept("plan-tangent" if len(variables) == 2 else "approximation-lineaire")
    affine = expand(image + sum(s * (v - a) for v, a, s in zip(variables, point, slopes, strict=True)))
    body = _affine(image, slopes, problem)
    equation = plane.value(affine, "pv_plane", derivation=rf"{body} = {to_latex(affine)}")
    if len(variables) == 2:
        plane.add(paragraph("pv.plane.formula"))
        plane.add(math(r"z = f(a, b) + f'_x(a, b)\,(x - a) + f'_y(a, b)\,(y - b)"))
        plane.add(math(rf"z = {body}", ids))
        plane.add(math(rf"z = {trace.ref(equation)}", [equation]))
        normal = point_latex([to_latex(slopes[0]), to_latex(slopes[1]), "-1"])
        plane.add(paragraph("pv.plane.normal"), math(rf"\vec{{n}} = {normal}"))
        plane.concept("approximation-lineaire")
        plane.add(paragraph("pv.plane.approximation"), math(rf"f(x, y) {APPROX} {to_latex(affine)}"))
        trace.conclusion.append(result("pv.conclusion.plane", value=val(equation)))
    else:
        plane.add(paragraph("pv.linear.formula"))
        plane.add(math(rf"f{args} {APPROX} {body}"))
        plane.add(math(rf"f{args} {APPROX} {trace.ref(equation)}", [equation]))
        trace.conclusion.append(result("pv.conclusion.linear", value=val(equation)))
    summary["plane"] = srepr(affine)
    trace.questions.append({"id": "plane", "kind": "pv.plane", "stepId": plane.id, "answerType": "expression", "decomposes": False,
                            "prompt": text("pv.q.plane" if len(variables) == 2 else "pv.q.linear", point=tex(at))})


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    values = answer.get("values", {}) or {}
    partials = [diff(problem.f, v) for v in problem.variables]
    if kind == "pv.partials":
        wrong = [v.name for v, d in zip(problem.variables, partials, strict=True) if not same(typed(values.get(v.name), f"values.{v.name}", problem.variables), d)]
        return verdict("incorrect", "pv.check.partials", wrong) if wrong else verdict("correct")
    if kind == "pv.gradient":
        wrong = [v.name for v, d in zip(problem.variables, partials, strict=True) if not same(typed(values.get(v.name), f"values.{v.name}"), _value(d, problem))]
        return verdict("incorrect", "pv.check.gradient", wrong) if wrong else verdict("correct")
    if kind == "pv.plane":
        raw = str(answer.get("value", "")).strip()
        if raw.replace(" ", "").startswith("z="):
            raw = raw.split("=", 1)[1]
        affine = _value(problem.f, problem) + sum(_value(d, problem) * (v - a) for v, a, d in zip(problem.variables, problem.point, partials, strict=True))
        return verdict("correct") if same(typed(raw, "value", problem.variables), affine) else verdict("incorrect", "pv.check.plane")
    raise InvalidInput("an.error.question", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: a quadratic; 2: with a cross term or a cube; 3: an exponential or a logarithm."""
    rng = random.Random(f"{PAGE}-{level}-{seed}")
    x, y = Symbol("x"), Symbol("y")
    nonzero = lambda n: rng.choice([k for k in range(-n, n + 1) if k])
    a, b = rng.randint(-2, 3), nonzero(3)
    if level <= 1:
        f = written(rng.randint(1, 3) * x**2 + rng.randint(1, 3) * y**2 + nonzero(4) * x)
    elif level == 2:
        f = written(x**2 * y + nonzero(3) * x * y**2 + nonzero(5) * y)
    else:
        shape = rng.choice(("exp", "ln"))
        f = "(x + y)*exp(x)" if shape == "exp" else f"ln({rng.randint(1, 3)} + x^2 + y^2)"
        if shape == "exp":
            a = 0
    return {"count": 2, "f": f, "a": str(a), "b": str(b), "c": ""}

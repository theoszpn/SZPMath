"""Points critiques (SPEC §11.3, §12.2): the first-order system, the Hessian and the nature of each
critical point for two variables (`det H` and `∂²f/∂x²`) or three (signs of the eigenvalues),
convexity of a quadratic, and the extrema on a rectangle.

The system of two equations is solved and explained by the code of `optimisation/sans_contrainte`.
"""

from __future__ import annotations

import itertools
import random
from dataclasses import dataclass

from sympy import Expr, Function, Matrix, N, Poly, Symbol, diff, exp, factor, log, radsimp, srepr, symbols

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import derivees, determinant
from ...methods.fonctions import Unsupported, zeros
from ...methods.reponses import real_number, same, typed, verdict, written
from ...parsing import parse_expression
from ...printing import point_latex, to_latex
from ...trace.figures import cell, plot, sample, table
from ...trace.matrices import matrices, parse_matrix
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val
from ..optimisation import sans_contrainte as sc

PAGE = "points-critiques"
TASKS = ("two", "three", "rectangle")
NATURES = ("min", "max", "saddle", "unknown")


@dataclass
class Point:
    point: tuple[Expr, ...]
    name: str
    nature: str = "unknown"
    value: Expr | None = None
    det: Expr | None = None
    signs: tuple[int, int, int] = (0, 0, 0)  # positive, negative, zero eigenvalues


@dataclass
class Problem:
    task: str
    f: Expr
    variables: tuple[Symbol, ...]
    partials: list[Expr]
    equations: list | None
    status: str
    points: list[Point]
    box: tuple[Expr, Expr, Expr, Expr] | None = None


def _eigen_signs(rows: list[list[Expr]]) -> tuple[int, int, int]:
    """How many eigenvalues of a symmetric matrix are positive, negative and zero (Descartes' rule,
    exact because every root of the characteristic polynomial is real)."""
    lam = Symbol("lambda")
    coefficients = [radsimp(c) for c in Matrix(rows).charpoly(lam).all_coeffs()]
    zero = 0
    while coefficients and sc._sign(coefficients[-1]) == 0:
        coefficients.pop()
        zero += 1
    signs = [sc._sign(c) for c in coefficients]
    kept = [s for s in signs if s]
    positive = sum(1 for a, b in itertools.pairwise(kept) if a != b)
    return positive, len(rows) - zero - positive, zero


def _nature(signs: tuple[int, int, int]) -> str:
    positive, negative, zero = signs
    if positive and negative:
        return "saddle"
    if zero:
        return "unknown"
    return "min" if positive else "max"


def _parse(input: dict) -> Problem:
    task = input.get("task", "two")
    if task not in TASKS:
        raise InvalidInput("pc.error.task", field="task")
    names = ("x", "y", "z") if task == "three" else ("x", "y")
    variables = tuple(Symbol(n, real=True) for n in names)
    f = parse_expression(str(input.get("f", "")), field="f", names={v.name: v for v in variables})
    if not f.free_symbols:
        raise InvalidInput("pc.error.constant", field="f")
    poly = f.as_poly(*variables)
    if poly is not None and (poly.total_degree() > sc.MAX_DEGREE or not all(c.is_Rational for c in poly.coeffs())):
        raise InvalidInput("pc.error.degree", field="f")
    partials = [sc._tidy(diff(f, v)) for v in variables]
    box = None
    if task == "rectangle":
        if poly is None:
            raise InvalidInput("pc.error.polynomial", field="f")
        box = tuple(real_number(input.get(key), key) for key in ("x0", "x1", "y0", "y1"))
        if not (box[0] < box[1]):
            raise InvalidInput("pc.error.bounds", field="x1")
        if not (box[2] < box[3]):
            raise InvalidInput("pc.error.bounds", field="y1")
    status, found, equations = "ok", [], None
    if any(not isinstance(g, (exp, log)) for g in f.atoms(Function)):
        status = "no_closed_form"
    else:
        equations = [sc._equation(p, variables) for p in partials]
        if any(e is None for e in equations):
            status, equations = "no_closed_form", None
        else:
            status, found = sc._real_solutions([e.expr for e in equations], variables)
    if status == "ok":
        holder = sc.Problem("two", f, variables, partials)
        found = [p for p in found if sc._defined(holder, p)]
        status = "ok" if found else "none"
    points = []
    for n, at in enumerate(found if status == "ok" else []):
        critical = Point(at, f"M_{{{n + 1}}}")
        substitution = dict(zip(variables, at, strict=True))
        critical.value = sc._tidy(f.subs(substitution))
        rows = [[sc._tidy(diff(f, a, b).subs(substitution)) for b in variables] for a in variables]
        critical.signs = _eigen_signs(rows)
        critical.nature = _nature(critical.signs)
        if len(variables) == 2:
            critical.det = sc._tidy(rows[0][0] * rows[1][1] - rows[0][1] ** 2)
        points.append(critical)
    return Problem(task, f, variables, partials, equations, status, points, box)


# ---------- the explanation ----------


def _convexity(f: Expr, variables: tuple[Symbol, ...]) -> str | None:
    """For a function of degree two: `convex`, `concave` or `neither` over the whole space."""
    poly = f.as_poly(*variables)
    if poly is None or poly.total_degree() != 2:
        return None
    positive, negative, zero = _eigen_signs([[diff(f, a, b) for b in variables] for a in variables])
    if not negative:
        return "convex" if not zero else "convex_wide"
    if not positive:
        return "concave" if not zero else "concave_wide"
    return "neither"


def _ask_point(problem: Problem) -> int:
    return next((n for n, c in enumerate(problem.points) if c.nature in ("min", "max")), 0)


def _critical_steps(trace: Trace, problem: Problem) -> tuple[Step, list[list[str]]] | None:
    """Gradient, system and critical points. None when the explanation ends there."""
    variables = problem.variables
    phase = trace.phase("critical", "pc.phase.critical")
    gradient = trace.step("pc.gradient", phase)
    gradient.title = text("pc.step.gradient")
    derivees.gradient(gradient, problem.f, variables)
    system = trace.step("pc.system", phase)
    system.title = text("pc.step.system")
    system.concept("point-critique")
    system.add(paragraph("pc.system.intro"))
    if problem.equations is not None:
        if len(variables) == 2:
            holder = sc.Problem("two", problem.f, variables, problem.partials, equations=problem.equations)
            sc._explain_system(system, holder)
        else:
            system.add(math(sc._cases([f"{to_latex(p)} = 0" for p in problem.partials])))
            if all(e.expr.as_poly(*variables).total_degree() <= 1 for e in problem.equations):
                system.add(paragraph("pc.system.linear"))
            else:
                system.add(paragraph("pc.system.solved"))
    if problem.status != "ok":
        system.add(result(f"pc.dead.{problem.status}", tone="rejected"))
        trace.conclusion = [result(f"pc.conclusion.{problem.status}", tone="rejected")]
        return None
    coordinates = []
    for c in problem.points:
        ids = [system.value(v, "sc_coordinate", derivation=rf"{to_latex(s)} = {to_latex(v)}") for s, v in zip(variables, c.point, strict=True)]
        coordinates.append(ids)
        system.add(math(rf"{c.name}\ {point_latex([trace.ref(i) for i in ids])}", ids))
    system.add(paragraph("pc.system.count", count=plain(len(problem.points)), list=tex(r",\ ".join(c.name for c in problem.points))))
    _ask_point(problem)
    trace.questions.append({"id": "point", "kind": "pc.point", "stepId": system.id, "answerType": "expressions", "decomposes": False, "prompt": text("pc.q.point"),
                            "options": [{"id": v.name, "latex": v.name} for v in variables]})
    return system, coordinates


def _explain_local(trace: Trace, problem: Problem) -> None:
    variables = problem.variables
    three = len(variables) == 3
    args = derivees.arguments(variables)
    trace.intro = [paragraph("pc.intro"), math(rf"f{args} = {to_latex(problem.f)}")]
    found = _critical_steps(trace, problem)
    if found is None:
        return
    _, _coordinates = found

    phase = trace.phase("nature", "pc.phase.nature")
    hessian = trace.step("pc.hessian", phase)
    hessian.title = text("pc.step.hessian")
    grid = derivees.hessian(hessian, problem.f, variables)

    nature = trace.step("pc.nature", phase)
    nature.title = text("pc.step.nature")
    nature.concept("extremum-local", "point-selle", *(("valeur-propre",) if three else ()))
    nature.add(paragraph("pc.nature.intro3" if three else "pc.nature.intro"))
    children, value_ids, numerics = [], [], []
    for c in problem.points:
        child = nature.child("pc.point_nature")
        child.title = text("pc.point.title", name=tex(c.name), point=tex(point_latex(c.point)))
        numeric = derivees.hessian_at(child, grid, variables, c.point)
        numerics.append(numeric)
        if three:
            lam = symbols("lambda")
            polynomial = factor(Matrix(numeric.rows).charpoly(lam).as_expr())
            child.add(paragraph("pc.eigen.polynomial"), math(rf"\det(H - \lambda I) = 0 \iff {to_latex(polynomial)} = 0"))
            roots = Poly(polynomial, lam).all_roots() if all(x.is_Rational for x in Poly(polynomial, lam).coeffs()) else []
            if roots and all(r.is_rational for r in roots):
                child.add(math(r",\quad ".join(rf"\lambda_{{{i + 1}}} = {to_latex(r)}" for i, r in enumerate(roots))))
            child.add(paragraph("pc.eigen.signs", positive=plain(c.signs[0]), negative=plain(c.signs[1]), zero=plain(c.signs[2])))
            child.add(paragraph(f"pc.verdict3.{c.nature}", name=tex(c.name)))
        else:
            det_id = determinant.explain(child, numeric, r"\det(H)")
            first = numeric.ref(0, 0)
            child.add(math(rf"\dfrac{{\partial^2 f}}{{\partial x^2}}{point_latex(c.point)} = {first}", [numeric.ids[0][0]]))
            child.add(paragraph(f"pc.verdict.{c.nature}", det=val(det_id), second=val(numeric.ids[0][0]), name=tex(c.name)))
        value_id = child.value(c.value, "sc_value", derivation=rf"f{point_latex(c.point)} = {to_latex(c.value)}")
        value_ids.append(value_id)
        child.add(math(rf"f({c.name}) = {trace.ref(value_id)}", [value_id]))
        children.append(child)
    nature.add(paragraph("pc.nature.below"))

    for c, value_id in zip(problem.points, value_ids, strict=True):
        trace.conclusion.append(result(f"pc.conclusion.{c.nature}", name=tex(c.name), point=tex(point_latex(c.point)), value=val(value_id)))

    kind = _convexity(problem.f, variables)
    if kind:
        convexity = trace.step("pc.convexity", phase)
        convexity.title = text("pc.step.convexity")
        convexity.concept("convexe" if not kind.startswith("concave") else "concave", "valeur-propre", "extremum-global")
        convexity.add(paragraph("pc.convexity.intro"), matrices("H =", numerics[0].item()))
        convexity.add(paragraph(f"pc.convexity.{kind}"))
        if len(problem.points) == 1 and problem.points[0].nature in ("min", "max"):
            trace.conclusion.append(callout("remark", f"pc.global.{problem.points[0].nature}"))

    if not three:
        drawing = trace.step("pc.drawing", phase)
        drawing.title = text("pc.step.drawing")
        drawing.concept("ligne-de-niveau")
        holder = sc.Problem("two", problem.f, variables, problem.partials,
                            points=[sc.Critical(c.point, c.name, c.nature, value=c.value) for c in problem.points])
        drawing.add(paragraph("pc.drawing.intro"), sc._figure(holder, value_ids))

    n = _ask_point(problem)
    c, child = problem.points[n], children[n]
    where = {"name": tex(c.name), "point": tex(point_latex(c.point))}
    size = len(variables)
    trace.questions.append({"id": "hessian", "kind": "pc.hessian", "stepId": child.id, "answerType": "matrix", "shape": {"rows": size, "cols": size}, "decomposes": False, "prompt": text("pc.q.hessian", **where)})
    trace.questions.append({"id": "nature", "kind": "pc.nature", "stepId": child.id, "answerType": "choice", "decomposes": False, "prompt": text("pc.q.nature", **where),
                            "options": [{"id": k, "key": f"pc.choice.{k}"} for k in NATURES]})


# ---------- the rectangle ----------


@dataclass
class Candidate:
    point: tuple[Expr, Expr]
    value: Expr
    where: str  # "side" | "corner" | "inside"


def _sides(problem: Problem) -> list[tuple[int, Expr, Expr, Expr]]:
    """The four sides: (fixed variable, its value, range of the other)."""
    x0, x1, y0, y1 = problem.box
    return [(1, y0, x0, x1), (1, y1, x0, x1), (0, x0, y0, y1), (0, x1, y0, y1)]


def _side_study(problem: Problem, fixed: int, level: Expr, low: Expr, high: Expr) -> tuple[Symbol, Expr, list[Expr]]:
    variables = problem.variables
    free = variables[1 - fixed]
    g = sc._tidy(problem.f.subs(variables[fixed], level))
    derivative = diff(g, free)
    try:
        roots = [] if derivative == 0 else [r for r in zeros(derivative, free) if low < r < high]
    except (Unsupported, TypeError) as exc:
        raise InvalidInput("pc.error.side", field="f") from exc
    return free, g, roots


def _candidates(problem: Problem) -> list[Candidate]:
    variables = problem.variables
    x0, x1, y0, y1 = problem.box
    value = lambda p: sc._tidy(problem.f.subs(dict(zip(variables, p, strict=True))))
    out = [Candidate(p, value(p), "corner") for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    for fixed, level, low, high in _sides(problem):
        _, _, roots = _side_study(problem, fixed, level, low, high)
        for root in roots:
            point = (root, level) if fixed == 1 else (level, root)
            out.append(Candidate(point, value(point), "side"))
    for c in problem.points:
        if x0 < c.point[0] < x1 and y0 < c.point[1] < y1:
            out.append(Candidate((c.point[0], c.point[1]), c.value, "inside"))
    return out


def _explain_rectangle(trace: Trace, problem: Problem) -> None:
    variables = problem.variables
    x0, x1, y0, y1 = problem.box
    box = rf"{to_latex(x0)} \le x \le {to_latex(x1)} \qquad {to_latex(y0)} \le y \le {to_latex(y1)}"
    trace.intro = [paragraph("pc.intro.rectangle"), math(rf"f(x, y) = {to_latex(problem.f)}"), math(box)]
    if problem.status not in ("ok", "none"):
        raise InvalidInput("pc.error.rectangle_system", field="f")

    boundary = trace.step("pc.boundary", trace.phase("boundary", "pc.phase.boundary"))
    boundary.title = text("pc.step.boundary")
    boundary.concept("extremum-global")
    boundary.add(paragraph("pc.boundary.intro"))
    for fixed, level, low, high in _sides(problem):
        free, g, roots = _side_study(problem, fixed, level, low, high)
        name = f"{variables[fixed].name} = {to_latex(level)}"
        child = boundary.child("pc.side")
        child.title = text("pc.side.title", side=tex(name))
        derivative = diff(g, free)
        child.add(math(rf"g({free.name}) = {to_latex(g)} \qquad g'({free.name}) = {to_latex(derivative)}"))
        if derivative == 0:
            child.add(paragraph("pc.side.constant"))
        elif roots:
            child.add(paragraph("pc.side.zeros"), math(r",\quad ".join(f"{free.name} = {to_latex(r)}" for r in roots)))
        else:
            child.add(paragraph("pc.side.monotone"))
        for at in (low, *roots, high):
            v = sc._tidy(g.subs(free, at))
            value_id = child.value(v, "sc_value", derivation=rf"g({to_latex(at)}) = {to_latex(v)}")
            child.add(math(rf"g({to_latex(at)}) = {trace.ref(value_id)}", [value_id]))

    inside = trace.step("pc.inside", trace.phase("inside", "pc.phase.inside"))
    inside.title = text("pc.step.inside")
    inside.concept("point-critique")
    derivees.gradient(inside, problem.f, variables)
    if problem.equations is not None:
        holder = sc.Problem("two", problem.f, variables, problem.partials, equations=problem.equations)
        sc._explain_system(inside, holder)
    kept = [c for c in problem.points if x0 < c.point[0] < x1 and y0 < c.point[1] < y1]
    if kept:
        inside.add(paragraph("pc.inside.kept", list=tex(r",\ ".join(point_latex(c.point) for c in kept))))
    else:
        inside.add(paragraph("pc.inside.none"))

    compare = trace.step("pc.compare", trace.phase("compare", "pc.phase.compare"))
    compare.title = text("pc.step.compare")
    candidates = _candidates(problem)
    ids = [compare.value(c.value, "sc_value", derivation=rf"f{point_latex(c.point)} = {to_latex(c.value)}") for c in candidates]
    head = [cell("(x, y)"), cell("f(x, y)")]
    compare.add(table(head, [[cell(point_latex(c.point)), cell(trace.ref(i))] for c, i in zip(candidates, ids, strict=True)]))
    best = max(range(len(candidates)), key=lambda i: N(candidates[i].value, 30))
    worst = min(range(len(candidates)), key=lambda i: N(candidates[i].value, 30))
    for key, index in (("max", best), ("min", worst)):
        reached = dict.fromkeys(point_latex(c.point) for c in candidates if same(c.value, candidates[index].value))
        trace.conclusion.append(result(f"pc.conclusion.rectangle.{key}", value=val(ids[index]), points=tex(r",\ ".join(reached))))
    try:
        pad = max(x1 - x0, y1 - y0) / 8
        view = {"x": (x0 - pad, x1 + pad), "y": (y0 - pad, y1 + pad)}
        grid = sample(problem.f, *variables, view)
        known = sorted(v for v in grid["values"] if v is not None)
        levels = sorted({float(f"{known[int(q * (len(known) - 1))]:.6g}") for q in (0.05, 0.2, 0.4, 0.65, 0.9)})
        points = [{"x": N(candidates[i].point[0]), "y": N(candidates[i].point[1]), "role": "optimum", "label": label, "value": ids[i]}
                  for i, label in ((best, "max"), (worst, "min"))]
        compare.add(plot("pc.figure", view, "x", "y", region=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
                         contours=[{"grid": grid, "levels": levels, "role": "level"}], points=points))
    except Exception:  # noqa: BLE001, S110 - a drawing is a complement
        pass
    trace.questions.append({"id": "extrema", "kind": "pc.extrema", "stepId": compare.id, "answerType": "expressions", "decomposes": False, "prompt": text("pc.q.extrema"),
                            "options": [{"id": "max", "key": "pc.answer.max"}, {"id": "min", "key": "pc.answer.min"}]})


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    trace = Trace(PAGE, input, options.get("locale", "fr"))
    if problem.task == "rectangle":
        _explain_rectangle(trace, problem)
    else:
        _explain_local(trace, problem)
    trace.summary = {
        "status": problem.status,
        "points": [{"point": [srepr(v) for v in c.point], "nature": c.nature, "value": srepr(c.value)} for c in problem.points],
    }
    if problem.task == "rectangle":
        values = [c.value for c in _candidates(problem)]
        trace.summary["max"] = srepr(max(values, key=lambda v: N(v, 30)))
        trace.summary["min"] = srepr(min(values, key=lambda v: N(v, 30)))
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    values = answer.get("values", {}) or {}
    asked = problem.points[_ask_point(problem)] if problem.points else None
    if kind == "pc.point":
        given = tuple(typed(values.get(v.name), f"values.{v.name}") for v in problem.variables)
        ok = any(all(same(a, b) for a, b in zip(given, c.point, strict=True)) for c in problem.points)
        return verdict("correct") if ok else verdict("incorrect", "pc.check.point")
    if kind == "pc.hessian":
        rows = parse_matrix(answer.get("matrix"), "matrix", max_rows=3, max_cols=3)
        at = dict(zip(problem.variables, asked.point, strict=True))
        expected = [[diff(problem.f, a, b).subs(at) for b in problem.variables] for a in problem.variables]
        ok = len(rows) == len(expected) and all(len(r) == len(e) and all(same(g, w) for g, w in zip(r, e, strict=True)) for r, e in zip(rows, expected, strict=True))
        return verdict("correct") if ok else verdict("incorrect", "pc.check.hessian")
    if kind == "pc.nature":
        choice = str(answer.get("choice", ""))
        if not choice:
            raise InvalidInput("an.error.no_choice", field="choice")
        return verdict("correct") if choice == asked.nature else verdict("incorrect", f"pc.check.{asked.nature}")
    if kind == "pc.extrema":
        found = [c.value for c in _candidates(problem)]
        expected = {"max": max(found, key=lambda v: N(v, 30)), "min": min(found, key=lambda v: N(v, 30))}
        wrong = [key for key, v in expected.items() if not same(typed(values.get(key), f"values.{key}"), v)]
        return verdict("incorrect", "pc.check.extrema", wrong) if wrong else verdict("correct")
    raise InvalidInput("an.error.question", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: a quadratic; 2: two or more critical points; 3: a cubic. The same exercise carries
    the function of three variables and the rectangle."""
    rng = random.Random(f"{PAGE}-{level}-{seed}")
    x, y, z = Symbol("x"), Symbol("y"), Symbol("z")
    f = sc._quadratic(rng, min(level, 2)) if level <= 1 else sc._cubic(rng) if level >= 3 or rng.random() < 0.5 else sc._quadratic(rng, 2)
    a, b, c = rng.randint(-3, 3), rng.randint(-3, 3), rng.randint(-3, 3)
    three = (x - a) ** 2 + rng.randint(1, 3) * (y - b) ** 2 + rng.randint(1, 3) * (z - c) ** 2 + rng.randint(0, 9)
    px, py = rng.randint(1, 2), rng.randint(2, 3)
    box = (x - px) ** 2 + (y - py) ** 2 - rng.randint(1, 6)
    return {"f": f, "three": written(three.expand()), "rectangle": {"f": written(box.expand()), "x0": "0", "x1": "3", "y0": "1", "y1": "5"}}

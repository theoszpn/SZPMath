"""Lagrange multipliers: one equality constraint, two or three variables (SPEC §11.6, §12.6).

The page writes the constraint `g = c`, the Lagrangian in the chosen convention, its partial
derivatives and the system they give. The critical points are those where the two gradients are
collinear and the gradient of g is not zero: they are found from the relations between pairs of
equations, then explained either by writing each variable from lambda (equations of the first
degree in the variables) or by eliminating lambda. No critical point, infinitely many of them
and systems without a closed form are results with their explanation.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, replace
from itertools import combinations

from sympy import (
    Add,
    Expr,
    Integer,
    Matrix,
    Mul,
    N,
    Poly,
    PolynomialError,
    Pow,
    Rational,
    RootOf,
    Symbol,
    count_ops,
    diff,
    evaluate,
    expand,
    factor_list,
    factor_terms,
    groebner,
    log,
    srepr,
    together,
)
from sympy import I as IMAGINARY
from sympy import solve as sympy_solve
from sympy.core.numbers import NumberSymbol

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import derivees, determinant
from ...parsing import DECISION_NAMES, parse_expression, parse_relation
from ...printing import decimal_latex, point_latex, to_latex
from ...trace.figures import cell, plot, sample, table, words
from ...trace.matrices import Grid, matrices
from ...trace.model import Step, Trace, callout, math, paragraph, result, tex, text, val

PAGE = "lagrange"
FAMILIES = (("x", "y", "z"), ("x1", "x2", "x3"))
MAX_DEGREE = 4
MAX_SIZE = 60  # operations in an input, and in a solution that is still worth reading
MAX_POINTS = 16
LAGRANGIAN = r"\mathcal{L}"
APPROX = r"\approx"
TOLERANCE = 1e-12


@dataclass(frozen=True)
class Problem:
    f: Expr
    g: Expr
    c: Expr
    variables: tuple[Symbol, ...]
    convention: str  # "plus" | "minus"
    positive: bool
    name: str  # LaTeX name of the objective

    @property
    def s(self) -> int:
        return 1 if self.convention == "plus" else -1

    @property
    def df(self) -> list[Expr]:
        return [diff(self.f, v) for v in self.variables]

    @property
    def dg(self) -> list[Expr]:
        return [diff(self.g, v) for v in self.variables]


@dataclass
class Point:
    coordinates: tuple[Expr, ...]
    multiplier: Expr  # in the chosen convention
    value: Expr
    index: int  # the equation lambda is read from


@dataclass
class Analysis:
    status: str  # ok | none | infinite | no_closed_form
    points: list[Point]


# ---------- reading the input ----------


def _supported(expr: Expr) -> bool:
    """Sums, products, rational powers and logarithms of the variables: what can be solved here."""
    if expr.is_Symbol or expr.is_Rational or isinstance(expr, NumberSymbol):
        return True
    if isinstance(expr, Add | Mul | log):
        return all(_supported(a) for a in expr.args)
    if isinstance(expr, Pow):
        exponent = expr.exp
        return bool(exponent.is_Rational) and abs(exponent) <= MAX_DEGREE and exponent.q <= MAX_DEGREE and _supported(expr.base)
    return False


def _checked(expr: Expr, variables: tuple[Symbol, ...], field: str) -> Expr:
    if not _supported(expr):
        raise InvalidInput("lag.error.function", field=field)
    if count_ops(expr) > MAX_SIZE:
        raise InvalidInput("lag.error.too_long", field=field)
    if expr.is_polynomial(*variables) and expr.free_symbols and Poly(expr, *variables).total_degree() > MAX_DEGREE:
        raise InvalidInput("lag.error.degree", field=field)
    return expr


def _parse(input: dict) -> Problem:
    convention = input.get("convention", "plus")
    if convention not in ("plus", "minus"):
        raise InvalidInput("lag.error.convention", field="convention")
    positive = bool(input.get("positive", True))
    f = parse_expression(str(input.get("f", "")), DECISION_NAMES, field="f")
    left, sign, right = parse_relation(str(input.get("constraint", "")), DECISION_NAMES, field="constraint")
    if sign != "=":
        raise InvalidInput("lag.error.not_equality", field="constraint")

    used = {s.name for e in (f, left, right) for s in e.free_symbols}
    family = next((names for names in FAMILIES if used <= set(names)), None)
    if family is None:
        raise InvalidInput("lag.error.variables", field="f")
    names = tuple(n for n in family if n in used)
    if len(names) < 2:
        raise InvalidInput("lag.error.one_variable", field="f")
    # With positive variables, the symbols know it: radicals and logarithms then simplify.
    variables = tuple(Symbol(n, positive=True) if positive else Symbol(n, real=True) for n in names)
    known = {Symbol(n, real=True): v for n, v in zip(names, variables, strict=True)}
    f, left, right = (e.xreplace(known) for e in (f, left, right))

    if not f.free_symbols:
        raise InvalidInput("lag.error.constant_objective", field="f")
    if not right.free_symbols:
        g, c = left, right
    elif not left.free_symbols:
        g, c = right, left
    else:
        constant, g = expand(left - right).as_independent(*variables, as_Add=True)
        c = -constant
    if not g.free_symbols:
        raise InvalidInput("lag.error.constant_constraint", field="constraint")
    if not c.is_Rational:
        raise InvalidInput("lag.error.constant_value", field="constraint")
    _checked(f, variables, "f")
    _checked(g, variables, "constraint")
    return Problem(f, g, c, variables, convention, positive, "z" if family == FAMILIES[1] else "f")


# ---------- the critical points ----------


def _numer(expr: Expr) -> Expr:
    return together(expr).as_numer_denom()[0]


def _number(expr: Expr) -> complex:
    return complex(N(expr, 30))


def _zero_at(expr: Expr, at: dict) -> bool:
    try:
        value = _number(expr.subs(at))
    except (TypeError, ValueError):
        return False
    return abs(value) < TOLERANCE * 1000


def _real_solutions(problem: Problem, equations: list[Expr]) -> tuple[str, list[tuple[Expr, ...]]]:
    """The real solutions (positive ones if asked) of the equations in the variables."""
    variables = problem.variables
    equations = [e for e in equations if e != 0]
    if any(not e.free_symbols for e in equations):
        return "ok", []
    try:
        found = sympy_solve(equations, list(variables), dict=True)
    except Exception:  # noqa: BLE001 - the SymPy solver gives up in many ways
        return "no_closed_form", []
    # SymPy answers nothing, silently, for some systems that do have solutions (roots of high degree).
    if not found and all(e.is_polynomial(*variables) for e in equations) and groebner(equations, *variables).exprs != [1]:
        return "no_closed_form", []
    out: list[tuple[Expr, ...]] = []
    for solution in found:
        if any(v not in solution or solution[v].free_symbols for v in variables):
            return "infinite", []
        point = tuple(solution[v] for v in variables)
        if any(c.has(RootOf) or count_ops(c) > MAX_SIZE for c in point):
            return "no_closed_form", []
        numbers = [_number(c) for c in point]
        if any(abs(n.imag) > TOLERANCE for n in numbers):
            continue
        if any(c.has(IMAGINARY) for c in point):
            return "no_closed_form", []
        if problem.positive and any(n.real <= TOLERANCE for n in numbers):
            continue
        if point not in out:
            out.append(point)
    if len(out) > MAX_POINTS:
        return "no_closed_form", []
    return "ok", sorted(out, key=lambda p: [_number(c).real for c in p])


def _relation(problem: Problem, i: int, j: int) -> Expr:
    """What is left of equations i and j once lambda is eliminated."""
    df, dg = problem.df, problem.dg
    return df[i] * dg[j] - df[j] * dg[i]


def _analyse(problem: Problem) -> Analysis:
    n = len(problem.variables)
    equations = [_numer(_relation(problem, i, j)) for i, j in combinations(range(n), 2)]
    equations.append(_numer(problem.g - problem.c))
    status, solutions = _real_solutions(problem, equations)
    if status != "ok":
        return Analysis(status, [])
    points: list[Point] = []
    for coordinates in solutions:
        at = dict(zip(problem.variables, coordinates, strict=True))
        # Clearing denominators may add points where the functions are not defined: check in the originals.
        if not _zero_at(problem.g - problem.c, at) or not all(_zero_at(_relation(problem, i, j), at) for i, j in combinations(range(n), 2)):
            continue
        index = next((i for i, d in enumerate(problem.dg) if not _zero_at(d, at)), None)
        if index is None:
            continue
        multiplier = together(-problem.s * problem.df[index].subs(at) / problem.dg[index].subs(at))
        value = _tidy(problem.f.subs(at))
        points.append(Point(coordinates, _tidy(multiplier), value, index))
    return Analysis("ok" if points else "none", points)


def _tidy(expr: Expr) -> Expr:
    return expr if expr.is_Rational else expr.radsimp()


def _equal_values(a: Expr, b: Expr) -> bool:
    difference = expand(a - b)
    if difference == 0:
        return True
    return difference.equals(0) is True


def _best(points: list[Point], problem: Problem) -> int:
    """The point the checkpoints ask about: the largest value of the objective."""
    values = [_number(p.value).real for p in points]
    return values.index(max(values))


def _bordered(problem: Problem, point: Point) -> list[list[Expr]]:
    at = dict(zip(problem.variables, point.coordinates, strict=True))
    lagrangian = problem.f + problem.s * point.multiplier * problem.g
    x, y = problem.variables
    a, b = (_tidy(d.subs(at)) for d in problem.dg)
    r, s, t = (_tidy(diff(lagrangian, p, q).subs(at)) for p, q in ((x, x), (x, y), (y, y)))
    return [[Integer(0), a, b], [a, r, s], [b, s, t]]


def _nature(problem: Problem, point: Point) -> str | None:
    """Sign of the bordered Hessian with two variables; nothing with three."""
    if len(problem.variables) != 2:
        return None
    det = _number(Matrix(_bordered(problem, point)).det(method="berkowitz")).real
    return "unknown" if abs(det) < TOLERANCE else "max" if det > 0 else "min"


# ---------- notation ----------


def _lambda() -> Symbol:
    return Symbol("lambda", real=True)


def _args(problem: Problem) -> str:
    return derivees.arguments(problem.variables)


def _objective(problem: Problem) -> str:
    return f"{problem.name}{_args(problem)}"


def _cases(rows: list[str]) -> str:
    body = r" \\ ".join(rows)
    return rf"\begin{{cases}} {body} \end{{cases}}"


def _listed(items: list[str]) -> str:
    return r",\quad ".join(items)


def _chain(*links: str) -> str:
    """Equalities of one quantity, without repeating a link."""
    return " = ".join(link for n, link in enumerate(links) if n == 0 or links[n - 1] != link)


def _substituted(expr: Expr, at: dict) -> str:
    """The expression with the numbers written in place of the variables, before any computation."""
    with evaluate(False):
        replaced = expr.xreplace(at)
    return to_latex(replaced)


def _approximation(value: Expr, places: int, locale: str) -> str | None:
    """`= 5,6` or `≈ 1,41` after an exact writing; None when there is nothing to add."""
    if value.is_integer:
        return None
    if value.is_Rational:
        decimal = decimal_latex(value, places, locale)
        return f"{'=' if decimal[1] else APPROX} {decimal[0]}"
    rounded = Rational(round(N(value, 30) * 10**places), 10**places)
    decimal = decimal_latex(rounded, places, locale)
    return f"{APPROX} {decimal[0] if decimal else to_latex(rounded, locale)}"


def _point_name(analysis: Analysis, k: int) -> str:
    return "M" if len(analysis.points) == 1 else f"M_{{{k + 1}}}"


# ---------- the explanation ----------


def _explain_constraint(trace: Trace, phase: str, problem: Problem) -> None:
    step = trace.step("lag.constraint", phase)
    step.title = text("lag.step.constraint")
    step.concept("contrainte")
    step.add(paragraph("lag.constraint.intro"))
    step.add(math(rf"g{_args(problem)} = {to_latex(problem.g)}, \qquad c = {to_latex(problem.c)}"))
    step.add(paragraph("lag.constraint.regular_why"))
    derivees.gradient(step, problem.g, problem.variables, "g")
    equations = [_numer(d) for d in problem.dg] + [_numer(problem.g - problem.c)]
    status, singular = _real_solutions(problem, equations)
    if status == "ok" and not singular:
        step.add(paragraph("lag.constraint.regular.positive" if problem.positive else "lag.constraint.regular"))
    elif status == "ok":
        step.add(callout("warning", "lag.constraint.singular", points=tex(_listed([point_latex(p) for p in singular]))))


def _explain_resolution_lambda(step: Step, problem: Problem, analysis: Analysis, exprs: list[Expr]) -> list[list[str]] | None:
    """Each variable from lambda, then the constraint. None when the equations do not allow it."""
    variables, lam = problem.variables, _lambda()
    n = len(variables)
    try:
        polys = [Poly(e, *variables) for e in exprs[:n]]
    except PolynomialError:
        return None
    if any(p.total_degree() > 1 for p in polys):
        return None
    matrix = Matrix([[p.coeff_monomial(tuple(int(i == j) for i in range(n))) for j in range(n)] for p in polys])
    rhs = Matrix([-p.coeff_monomial((0,) * n) for p in polys])
    det = matrix.det(method="berkowitz")
    if expand(det) == 0:
        return None
    for point in analysis.points:
        if _zero_at(det, {lam: point.multiplier}):
            return None
    solved = [factor_terms(together(c)) for c in matrix.LUsolve(rhs)]
    step.add(paragraph("lag.solve.from_lambda"))
    step.add(math(_listed([f"{to_latex(v)} = {to_latex(e)}" for v, e in zip(variables, solved, strict=True)])))
    replaced = together(problem.g.xreplace(dict(zip(variables, solved, strict=True))))
    step.add(paragraph("lag.solve.into_constraint"))
    step.add(math(f"{to_latex(replaced)} = {to_latex(problem.c)}"))
    found: list[Expr] = []
    for point in analysis.points:
        if not any(_equal_values(point.multiplier, m) for m in found):
            found.append(point.multiplier)
    step.add(paragraph("lag.solve.lambda"))
    step.add(math(_listed([rf"\lambda = {to_latex(m)}" for m in found])))
    step.add(paragraph("lag.solve.back"))
    return [
        [rf"{to_latex(v)} = {_substituted(e, {lam: p.multiplier})} = {to_latex(c)}" for v, e, c in zip(variables, solved, p.coordinates, strict=True)]
        for p in analysis.points
    ]


def _reduced(problem: Problem, relation: Expr) -> tuple[Expr, list[Expr]]:
    """The relation without the factors that cannot be zero, and the factors removed."""
    constant, factors = factor_list(_numer(relation))
    kept, removed = [], []
    for base, power in factors:
        if not base.free_symbols or (problem.positive and base.is_positive):
            removed.append(base**power)
        else:
            kept.append(base)
    reduced = Mul(*kept) if kept else constant
    return reduced, removed


def _explain_resolution_elimination(step: Step, problem: Problem, analysis: Analysis) -> list[list[str]] | None:
    """Lambda isolated in the equations, then the relations between the variables."""
    variables = problem.variables
    n = len(variables)
    df, dg = problem.df, problem.dg
    usable = [i for i in range(n) if dg[i] != 0]
    step.add(paragraph("lag.solve.isolate"))
    if usable:
        sign = "-" if problem.s > 0 else ""
        step.add(math(_listed([rf"\lambda = {to_latex(together(-problem.s * df[i] / dg[i]))}" for i in usable])))
        step.add(math(
            rf"\lambda = {sign}\dfrac{{\partial {problem.name} / \partial {to_latex(variables[usable[0]])}}}"
            rf"{{\partial g / \partial {to_latex(variables[usable[0]])}}}"
        ))
    step.add(paragraph("lag.solve.equate"))
    relations: list[Expr] = []
    removed_any = False
    for i in range(n - 1):
        relation = _numer(_relation(problem, i, i + 1))
        if relation == 0:
            continue
        reduced, removed = _reduced(problem, relation)
        removed_any = removed_any or any(r.free_symbols for r in removed)
        factored = to_latex(relation.factor())
        short = to_latex(reduced)
        step.add(math(f"{factored} = 0" if factored == short else rf"{factored} = 0 \ \Longleftrightarrow\ {short} = 0"))
        relations.append(reduced)
    if removed_any:
        step.add(paragraph("lag.solve.simplify"))

    # Relations of the first degree give every variable from one of them: the constraint then has one unknown.
    linear = len(relations) == n - 1 and all(r.is_polynomial(*variables) and Poly(r, *variables).total_degree() == 1 for r in relations)
    if linear:
        for base in variables:
            others = [v for v in variables if v != base]
            solved = sympy_solve(relations, others, dict=True)
            if len(solved) == 1 and all(v in solved[0] and solved[0][v].free_symbols <= {base} for v in others):
                links = solved[0]
                step.add(paragraph("lag.solve.express", base=tex(to_latex(base))))
                step.add(math(_listed([f"{to_latex(v)} = {to_latex(links[v])}" for v in others])))
                replaced = together(problem.g.subs(links))
                step.add(paragraph("lag.solve.into_constraint"))
                step.add(math(f"{to_latex(replaced)} = {to_latex(problem.c)}"))
                index = variables.index(base)
                values = []
                for point in analysis.points:
                    if point.coordinates[index] not in values:
                        values.append(point.coordinates[index])
                step.add(math(_listed([f"{to_latex(base)} = {to_latex(v)}" for v in values])))
                out = []
                for point in analysis.points:
                    out.append([
                        f"{to_latex(v)} = {to_latex(c)}" if v == base else _chain(f"{to_latex(v)} = {to_latex(links[v])}", to_latex(c))
                        for v, c in zip(variables, point.coordinates, strict=True)
                    ])
                return out
    step.add(paragraph("lag.solve.with_constraint"))
    step.add(math(f"{to_latex(problem.g)} = {to_latex(problem.c)}"))
    return None


def _explain_points(step: Step, problem: Problem, analysis: Analysis, derivations: list[list[str]] | None) -> list[tuple[list[str], str]]:
    """The points and their multipliers, as values; returns the ids."""
    out = []
    for k, point in enumerate(analysis.points):
        ids = [step.value(c, "lag_coordinate", derivation=derivations[k][i] if derivations else None) for i, c in enumerate(point.coordinates)]
        at = dict(zip(problem.variables, point.coordinates, strict=True))
        i = point.index
        sign = "-" if problem.s > 0 else ""
        top, bottom = _tidy(problem.df[i].subs(at)), _tidy(problem.dg[i].subs(at))
        lambda_id = step.value(
            point.multiplier, "lag_multiplier",
            derivation=rf"\lambda = {sign}\dfrac{{{to_latex(top)}}}{{{to_latex(bottom)}}} = {to_latex(point.multiplier)}",
        )
        step.add(math(rf"{_point_name(analysis, k)}\ {point_latex([step.trace.ref(v) for v in ids])}, \qquad \lambda = {step.trace.ref(lambda_id)}", [*ids, lambda_id]))
        out.append((ids, lambda_id))
    return out


def _window(problem: Problem, points: list[Point]) -> dict:
    """A square-ish part of the plane around the origin and the critical points."""
    numbers = [[Rational(round(_number(c).real * 100), 100) for c in p.coordinates] for p in points]
    bounds = []
    for axis in (0, 1):
        marks = [Integer(0), *(n[axis] for n in numbers)]
        bounds.append((min(marks), max(marks)))
    span = max(high - low for low, high in bounds)
    span = span if span > 0 else Integer(2)
    out = {}
    for key, (low, high) in zip(("x", "y"), bounds, strict=True):
        below = Rational(1, 10) if problem.positive else Rational(2, 5)
        out[key] = (low - span * below, max(high, low + span) + span * Rational(3, 5))
    return out


def _figure(problem: Problem, analysis: Analysis, value_ids: list[str]) -> dict:
    x, y = problem.variables
    window = _window(problem, analysis.points)
    flat = {key: (float(low), float(high)) for key, (low, high) in window.items()}
    grid = sample(problem.f, x, y, flat)
    finite = sorted(v for v in grid["values"] if v is not None)
    levels = [finite[int(q * (len(finite) - 1))] for q in (0.08, 0.25, 0.45, 0.65, 0.85)] if finite else []
    levels += [float(_number(p.value).real) for p in analysis.points]
    contours = [
        {"grid": grid, "levels": sorted(set(levels)), "role": "level"},
        {"grid": sample(problem.g, x, y, flat), "levels": [problem.c], "role": "constraint"},
    ]
    points = []
    for k, point in enumerate(analysis.points):
        label = "M" if len(analysis.points) == 1 else f"M_{k + 1}"
        a, b = (_number(c).real for c in point.coordinates)
        points.append({"x": a, "y": b, "role": "optimum", "label": label, "value": value_ids[k]})
    labels = [s.name if len(s.name) == 1 else f"{s.name[0]}_{s.name[1:]}" for s in problem.variables]
    return plot("lag.figure", window, labels[0], labels[1], contours=contours, points=points)


def _explain_nature(parent: Step, problem: Problem, analysis: Analysis, k: int) -> None:
    point = analysis.points[k]
    child = parent.child("lag.nature")
    child.title = text("lag.nature.title", name=tex(_point_name(analysis, k)))
    child.collapsed = True
    child.concept("hessienne-bordee")
    child.add(paragraph("lag.nature.intro"))
    rows = _bordered(problem, point)
    grid = Grid.produced(child, rows, "lag_bordered")
    x, y = (to_latex(v) for v in problem.variables)
    child.add(math(
        rf"H = \begin{{pmatrix}} 0 & g'_{{{x}}} & g'_{{{y}}} \\ g'_{{{x}}} & \mathcal{{L}}''_{{{x}{x}}} & \mathcal{{L}}''_{{{x}{y}}}"
        rf" \\ g'_{{{y}}} & \mathcal{{L}}''_{{{x}{y}}} & \mathcal{{L}}''_{{{y}{y}}} \end{{pmatrix}}"
    ))
    child.add(matrices("H =", grid.item()))
    det_id = determinant.explain(child, grid, r"\det(H)")
    nature = _nature(problem, point)
    child.add(result(f"lag.nature.{nature}", det=val(det_id), name=tex(_point_name(analysis, k))))
    child.add(callout("remark", "lag.nature.quadratic"))


def _explain_multiplier(trace: Trace, phase: str, problem: Problem, analysis: Analysis, k: int, ids: tuple[list[str], str], value_id: str, places: int) -> tuple[str, Expr]:
    """The meaning of lambda, checked by solving again with one more unit. Returns the step id and the effect."""
    point = analysis.points[k]
    locale = trace.locale
    effect = -problem.s * point.multiplier  # the rate of change of the optimal value with c
    more = problem.c + 1
    step = trace.step("lag.multiplier", phase)
    step.title = text("lag.step.multiplier")
    step.concept("multiplicateur-de-lagrange")
    size = _number(effect).real
    key = "lag.multiplier.zero" if abs(size) < TOLERANCE else "lag.multiplier.up" if size > 0 else "lag.multiplier.down"
    size_id = step.value(effect if size >= 0 else -effect, "lag_effect", derivation=rf"\left|{to_latex(point.multiplier)}\right| = {to_latex(effect if size >= 0 else -effect)}")
    step.add(paragraph(key, name=tex(_objective(problem)), c=tex(to_latex(problem.c)), more=tex(to_latex(more)), effect=val(size_id), multiplier=val(ids[1])))

    again = _analyse(replace(problem, c=more))
    if again.status == "ok":
        def distance(other: Point) -> float:
            return sum(abs(_number(a - b)) for a, b in zip(other.coordinates, point.coordinates, strict=True))

        moved = min(again.points, key=distance)
        gap = _tidy(moved.value - point.value)
        new_id = step.value(moved.value, "objective_value", derivation=rf"{problem.name}{point_latex(moved.coordinates)} = {to_latex(moved.value)}")
        gap_id = step.value(gap, "lag_effect", derivation=rf"{to_latex(moved.value)} - \left({to_latex(point.value)}\right) = {to_latex(gap)}")
        step.add(paragraph("lag.multiplier.again", more=tex(to_latex(more)), point=tex(point_latex(moved.coordinates)), value=val(new_id)))
        shown = _approximation(gap, max(places, 3), locale)
        line = rf"{trace.ref(new_id)} - {trace.ref(value_id)} = {trace.ref(gap_id)}" if point.value.is_Rational and moved.value.is_Rational else trace.ref(gap_id)
        step.add(math(f"{line} {shown}" if shown else line, [new_id, value_id, gap_id]))
        exact = _equal_values(gap, effect)
        step.add(paragraph("lag.multiplier.exact" if exact else "lag.multiplier.close"))
    else:
        step.add(paragraph("lag.multiplier.no_check", more=tex(to_latex(more))))
    other = "minus" if problem.convention == "plus" else "plus"
    step.add(callout("alternative", f"lag.alternative.{other}", opposite=tex(rf"\lambda = {to_latex(-point.multiplier)}")))
    return step.id, effect


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    method = input.get("method", "lagrange")
    if method == "kkt":
        from . import lagrange_kkt

        return lagrange_kkt.solve(input, options)
    problem = _parse(input)
    if method == "substitution":
        from . import lagrange_substitution

        return lagrange_substitution.solve(problem, input, options)
    if method != "lagrange":
        raise InvalidInput("lag.error.method", field="method")
    analysis = _analyse(problem)
    locale = options.get("locale", "fr")
    places = int(options.get("rounding", 2))
    echoed = {"f": str(input.get("f", "")), "constraint": str(input.get("constraint", "")), "convention": problem.convention, "positive": problem.positive}
    trace = Trace(PAGE, echoed, locale)
    variables, lam = problem.variables, _lambda()
    sign = "+" if problem.s > 0 else "-"
    constraint = f"{to_latex(problem.g)} = {to_latex(problem.c)}"
    trace.intro = [paragraph("lag.intro"), math(rf"{_objective(problem)} = {to_latex(problem.f)} \qquad {constraint}")]
    if problem.positive:
        trace.intro.append(math(_listed([f"{to_latex(v)} > 0" for v in variables])))
    trace.summary = {
        "status": analysis.status, "convention": problem.convention, "variables": [v.name for v in variables],
        "points": [
            {"point": [srepr(c) for c in p.coordinates], "multiplier": srepr(p.multiplier), "value": srepr(p.value), "nature": _nature(problem, p)}
            for p in analysis.points
        ],
    }

    # 1. The constraint and the Lagrangian.
    first = trace.phase("lagrangian", "lag.phase.lagrangian")
    _explain_constraint(trace, first, problem)

    lagrangian_step = trace.step("lag.lagrangian", first)
    lagrangian_step.title = text("lag.step.lagrangian")
    lagrangian_step.concept("lagrangien", "multiplicateur-de-lagrange")
    lagrangian_step.add(paragraph(f"lag.lagrangian.{problem.convention}"))
    constraint_zero = to_latex(expand(problem.g - problem.c))
    head = rf"{LAGRANGIAN}{derivees.arguments((*variables, lam))}"
    lagrangian_step.add(math(rf"{head} = {problem.name} {sign} \lambda\,(g - c) = {to_latex(problem.f)} {sign} \lambda \left({constraint_zero}\right)"))

    partial_step = trace.step("lag.partials", first)
    partial_step.title = text("lag.step.partials")
    function = problem.f + problem.s * lam * (problem.g - problem.c)
    grad = derivees.gradient(partial_step, function, (*variables, lam), LAGRANGIAN)

    # 2. The system and its resolution.
    second = trace.phase("resolution", "lag.phase.resolution")
    system_step = trace.step("lag.system", second)
    system_step.title = text("lag.step.system")
    system_step.concept("lagrangien", "gradient")
    system_step.add(paragraph("lag.system.intro"))
    system_step.add(math(_cases([f"{to_latex(e)} = 0" for e in grad.exprs])))
    system_step.add(paragraph("lag.system.constraint"))

    equations_question = {
        "id": "equations", "kind": "lag.equations", "stepId": partial_step.id, "answerType": "expressions", "decomposes": False, "prompt": text("lag.q.equations"),
        "options": [{"id": v.name, "key": f"lag.partial.{v.name}"} for v in variables],
    }
    trace.questions.append(equations_question)

    solve_step = trace.step("lag.solve", second)
    solve_step.title = text("lag.step.solve")
    if analysis.status != "ok":
        key = f"lag.dead.{analysis.status}"
        if analysis.status == "none" and problem.positive:
            key = "lag.dead.none_positive"
        solve_step.add(result(key, tone="rejected"))
        trace.conclusion = [result(f"lag.conclusion.{analysis.status}", tone="rejected")]
        return trace.to_dict()

    derivations = _explain_resolution_lambda(solve_step, problem, analysis, grad.exprs)
    if derivations is None:
        derivations = _explain_resolution_elimination(solve_step, problem, analysis)
    if problem.positive:
        solve_step.add(paragraph("lag.solve.positive"))
    point_ids = _explain_points(solve_step, problem, analysis, derivations)

    # 3. The value, the drawing, the nature of the points.
    third = trace.phase("value", "lag.phase.value")
    best = _best(analysis.points, problem)
    value_step = trace.step("lag.value", third)
    value_step.title = text("lag.step.value", name=tex(problem.name))
    value_step.concept("fonction-objectif")
    value_ids = []
    for k, point in enumerate(analysis.points):
        at = dict(zip(variables, point.coordinates, strict=True))
        value_id = value_step.value(point.value, "objective_value", derivation=_chain(f"{problem.name}{point_latex(point.coordinates)}", _substituted(problem.f, at), to_latex(point.value)))
        value_ids.append(value_id)
    if len(analysis.points) == 1:
        point = analysis.points[0]
        value_step.add(math(rf"{problem.name}{point_latex(point.coordinates)} = {trace.ref(value_ids[0])}", value_ids))
    else:
        value_step.add(paragraph("lag.value.compare", name=tex(problem.name)))
        rows = [
            [cell(rf"{_point_name(analysis, k)}\ {point_latex([trace.ref(i) for i in point_ids[k][0]])}"), cell(trace.ref(point_ids[k][1])), cell(trace.ref(value_ids[k]))]
            for k in range(len(analysis.points))
        ]
        numbers = [_number(p.value).real for p in analysis.points]
        marks = [{"row": k, "role": "result"} for k, v in enumerate(numbers) if v in (max(numbers), min(numbers))]
        value_step.add(table([words("lag.table.point"), cell(r"\lambda"), cell(_objective(problem))], rows, marks))
    decimals = []
    for k, point in enumerate(analysis.points):
        named = [*((to_latex(v), c) for v, c in zip(variables, point.coordinates, strict=True)), (problem.name, point.value)]
        for name, exact in named:
            shown = _approximation(exact, places, locale)
            if shown:
                index = "" if len(analysis.points) == 1 else rf"\ ({_point_name(analysis, k)})"
                decimals.append(f"{name} = {to_latex(exact, locale)} {shown}{index}")
    if decimals:
        value_step.add(paragraph("lag.value.decimal"), math(_listed(decimals)))
    if len(variables) == 2:
        value_step.add(paragraph("lag.figure.intro"))
        value_step.add(_figure(problem, analysis, value_ids))
        for k in range(min(len(analysis.points), 4)):
            _explain_nature(value_step, problem, analysis, k)

    multiplier_step, effect = _explain_multiplier(trace, third, problem, analysis, best, point_ids[best], value_ids[best], places)

    # Conclusion.
    point = analysis.points[best]
    if len(analysis.points) == 1:
        trace.conclusion = [result(
            "lag.conclusion.single", name=tex(_objective(problem)), point=tex(point_latex(point.coordinates)), value=val(value_ids[0]), multiplier=val(point_ids[0][1]),
        )]
        nature = _nature(problem, point)
        if nature:
            trace.conclusion.append(paragraph(f"lag.conclusion.nature.{nature}"))
    else:
        numbers = [_number(p.value).real for p in analysis.points]
        low = numbers.index(min(numbers))
        if all(_equal_values(p.value, point.value) for p in analysis.points):
            trace.conclusion = [result("lag.conclusion.same", name=tex(_objective(problem)), top=val(value_ids[best]))]
        else:
            named = lambda target: tex(r",\ ".join(_point_name(analysis, k) for k, p in enumerate(analysis.points) if _equal_values(p.value, target.value)))
            trace.conclusion = [result(
                "lag.conclusion.several", name=tex(_objective(problem)),
                high=named(point), top=val(value_ids[best]), low=named(analysis.points[low]), bottom=val(value_ids[low]),
            )]
        trace.conclusion.append(paragraph("lag.conclusion.several.note"))

    # Checkpoints: the point, the value, lambda, one more unit.
    several = len(analysis.points) > 1
    name = tex(_point_name(analysis, best))
    trace.questions.append({
        "id": "point", "kind": "lag.point", "stepId": solve_step.id, "answerType": "expressions", "decomposes": False,
        "prompt": text("lag.q.point_any" if several else "lag.q.point"),
        "options": [{"id": v.name, "latex": to_latex(v)} for v in variables],
    })
    trace.questions.append({
        "id": "value", "kind": "lag.value", "stepId": value_step.id, "answerType": "expression", "decomposes": False,
        "prompt": text("lag.q.value_largest" if several else "lag.q.value", name=tex(_objective(problem))),
    })
    trace.questions.append({
        "id": "multiplier", "kind": "lag.multiplier", "stepId": solve_step.id, "answerType": "expression", "decomposes": False,
        "prompt": text(f"lag.q.multiplier_at.{problem.convention}" if several else f"lag.q.multiplier.{problem.convention}", name=name),
    })
    trace.questions.append({
        "id": "effect", "kind": "lag.effect", "stepId": multiplier_step, "answerType": "number", "decomposes": False,
        "prompt": text("lag.q.effect_at" if several else "lag.q.effect", c=tex(to_latex(problem.c)), more=tex(to_latex(problem.c + 1)), name=name),
    })
    trace.summary["best"] = best
    trace.summary["effect"] = srepr(effect)
    return trace.to_dict()


# ---------- practice ----------


def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None, **params: str) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = params
    if wrong:
        out["wrong"] = wrong
    return out


def _typed(problem: Problem, source: str, field: str) -> Expr:
    """An expression typed by the student, in the variables and lambda (`λ` or `lambda`)."""
    source = re.sub(r"(?i)lambda|λ", " L ", source or "")
    names = {v.name: v for v in problem.variables} | {"L": _lambda()}
    parts = source.split("=")
    if len(parts) > 2 or (len(parts) == 2 and not all(p.strip() for p in parts)):
        raise InvalidInput("input.error.equation", field=field)
    left = parse_expression(parts[0], field=field, names=names)
    right = parse_expression(parts[1], field=field, names=names) if len(parts) == 2 else Integer(0)
    return left - right


def _proportional(given: Expr, expected: Expr) -> bool:
    """Same equation: `given = 0` and `expected = 0` differ by a non-zero number."""
    if expected == 0:
        return given == 0
    ratio = together(given / expected).cancel()
    return not ratio.free_symbols and ratio != 0


def _expression(problem: Problem, text_: str, field: str) -> Expr:
    return parse_expression(text_, field=field, names={v.name: v for v in problem.variables})


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (accepted, with a note), or `incorrect`."""
    if kind.startswith("lag.kkt_"):
        from . import lagrange_kkt

        return lagrange_kkt.check(kind, answer, context)
    if kind.startswith("lag.sub_"):
        from . import lagrange_substitution

        return lagrange_substitution.check(kind, answer, context)
    problem = _parse(context)
    variables, lam = problem.variables, _lambda()

    if kind == "lag.equations":
        typed = answer.get("values", {}) or {}
        given = [_typed(problem, str(typed.get(v.name, "")), f"values.{v.name}") for v in variables]
        wrong = {s: [v.name for v, g, df, dg in zip(variables, given, problem.df, problem.dg, strict=True) if not _proportional(g, df + s * lam * dg)] for s in (1, -1)}
        if not wrong[problem.s]:
            return _verdict("correct")
        if not wrong[-problem.s]:
            return _verdict("valid-alternative", f"lag.check.equations.{'minus' if problem.s > 0 else 'plus'}")
        return _verdict("incorrect", "lag.check.equations", wrong[problem.s])

    analysis = _analyse(problem)
    if analysis.status != "ok":
        raise InvalidInput("lag.check.unknown", field="kind")
    point = analysis.points[_best(analysis.points, problem)]

    if kind == "lag.point":
        typed = answer.get("values", {}) or {}
        given = [_expression(problem, str(typed.get(v.name, "")), f"values.{v.name}") for v in variables]
        if any(all(_equal_values(g, c) for g, c in zip(given, p.coordinates, strict=True)) for p in analysis.points):
            return _verdict("correct")
        at = dict(zip(variables, given, strict=True))
        wrong = [v.name for v, g, c in zip(variables, given, point.coordinates, strict=True) if not _equal_values(g, c)]
        on_constraint = _equal_values(problem.g.subs(at), problem.c)
        return _verdict("incorrect", "lag.check.point.not_critical" if on_constraint else "lag.check.point.off_constraint", wrong)

    given = _expression(problem, str(answer.get("value", "")), "value")

    if kind == "lag.value":
        if _equal_values(given, point.value):
            return _verdict("correct")
        other = any(_equal_values(given, p.value) for p in analysis.points)
        return _verdict("incorrect", "lag.check.value.smaller" if other else "lag.check.value")

    if kind == "lag.multiplier":
        if _equal_values(given, point.multiplier):
            return _verdict("correct")
        if _equal_values(given, -point.multiplier):
            return _verdict("valid-alternative", f"lag.check.multiplier.{'minus' if problem.s > 0 else 'plus'}")
        return _verdict("incorrect", "lag.check.multiplier")

    if kind == "lag.effect":
        effect = -problem.s * point.multiplier
        size = effect if _number(effect).real >= 0 else -effect
        if _equal_values(given, size) or _equal_values(given, effect):
            return _verdict("correct")
        return _verdict("incorrect", "lag.check.effect")

    raise InvalidInput("lag.check.unknown", field="kind")


# ---------- new exercises ----------


def _term(coefficient: int, body: str) -> str:
    return body if coefficient == 1 else f"{coefficient}{body}"


def _alternatives(level: int, rng: random.Random) -> dict:
    """The same level of exercise for the substitution (two variables) and the KKT conditions (outside the course)."""
    if level <= 2:
        substitution = None  # the linear constraint of the Lagrange exercise is solved for a variable as it stands
    else:
        m, n, q = rng.randint(1, 3), rng.randint(1, 3), rng.randint(1, 2)
        substitution = {"f": f"{_term(m * m, 'x')} + {_term(n * n, 'y')}", "constraint": f"x*y = {(m * n * q) ** 2}", "positive": True}
    if level <= 1:
        a, b = rng.randint(1, 5), rng.randint(1, 5)
        c = a + b + rng.choice((-4, -2, 2, 4)) if rng.random() < 0.5 else a + b + rng.randint(2, 6)
        kkt = {"f": f"(x - {a})^2 + (y - {b})^2", "constraint": f"x + y <= {c}", "constraint2": "", "goal": "min"}
    elif level == 2:
        p = rng.randint(2, 8)
        q = rng.choice((-1, 0, 1, 2, p))
        kkt = {"f": "x^2 + y^2", "constraint": f"x + y >= {p}", "constraint2": f"x >= {q}", "goal": "min"}
    else:
        p, q, r = rng.choice(((3, 4, 5), (4, 3, 5), (5, 12, 13), (6, 8, 10), (8, 6, 10)))
        bound = rng.choice(("x <= 0", f"x <= {r}"))
        kkt = {"f": f"{p}x + {q}y", "constraint": f"x^2 + y^2 <= {r * r}", "constraint2": bound, "goal": "max"}
    out: dict = {"kkt": kkt}
    if substitution:
        out["substitution"] = substitution
    return out


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Original data with a whole optimum: squares (1), a product (2), three symmetric variables (3)."""
    rng = random.Random(seed)
    own = _generate(level, rng)
    return {**own, "alternatives": _alternatives(level, random.Random(seed + 1))}


def _generate(level: int, rng: random.Random) -> dict:
    if level <= 1:
        a, b = rng.randint(1, 3), rng.randint(1, 3)
        p, q = rng.randint(1, 4), rng.randint(1, 4)
        t = rng.randint(1, 3)
        # The minimum of a x² + b y² on p x + q y = c is at (p b t ; q a t).
        total = (p * p * b + q * q * a) * t
        return {
            "f": f"{_term(a, 'x^2')} + {_term(b, 'y^2')}",
            "constraint": f"{_term(p, 'x')} + {_term(q, 'y')} = {total}",
            "convention": "plus",
            "positive": False,
        }
    if level == 2:
        p, q = rng.randint(1, 6), rng.randint(1, 6)
        t = rng.randint(1, 5)
        k = rng.randint(1, 3)
        return {
            "f": _term(k, "x*y"),
            "constraint": f"{_term(p, 'x')} + {_term(q, 'y')} = {2 * p * q * t}",
            "convention": "plus",
            "positive": True,
        }
    side = rng.randint(2, 7)
    k = rng.randint(1, 6)
    shape = rng.choice(("surface", "edges", "sum"))
    if shape == "surface":
        f, constraint = _term(k, "(x*y + y*z + x*z)"), f"x*y*z = {side**3}"
    elif shape == "edges":
        f, constraint = _term(k, "(x + y + z)"), f"x*y*z = {side**3}"
    else:
        f, constraint = _term(k, "x*y*z"), f"x + y + z = {3 * side}"
    return {"f": f, "constraint": constraint, "convention": "plus", "positive": True}

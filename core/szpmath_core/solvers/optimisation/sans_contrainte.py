"""Extrema without constraint of a function of two variables, or of one (SPEC §11.6, §12.6).

Two variables: gradient, system `∇f = 0`, critical points, Hessian, then `det(H)` and `Tr(H)`
at each point. One variable: `f'`, its zeros, `f''`, and the sign of `f'` when `f''` is zero.

The system is solved exactly or not at all: factors that never vanish (exponentials) and
denominators are removed, what remains must be polynomial with finitely many solutions.
Every other case is a result with its explanation.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from sympy import (
    Abs,
    CRootOf,
    Expr,
    Function,
    I,
    Integer,
    Mul,
    N,
    Poly,
    Rational,
    Symbol,
    diff,
    exp,
    expand,
    factor,
    factor_list,
    fraction,
    groebner,
    log,
    radsimp,
    solve_poly_system,
    srepr,
    together,
)

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import derivees, determinant
from ...parsing import DECISION_NAMES, parse_expression
from ...printing import decimal_latex, point_latex, to_latex
from ...trace.figures import plot, sample
from ...trace.matrices import par
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "sans-contrainte"
FAMILIES = (("x", "y"), ("x1", "x2"))
MAX_DEGREE = 6
APPROX = r"\approx"


@dataclass
class Critical:
    point: tuple[Expr, ...]
    name: str = ""
    nature: str = ""  # min | max | saddle | unknown | none
    det: Expr | None = None
    trace: Expr | None = None
    second: Expr | None = None
    value: Expr | None = None


@dataclass
class Equation:
    """One equation of `∇f = 0` (or `f' = 0`) once the parts that never vanish are removed."""

    expr: Expr
    exponential: bool
    denominator: bool


@dataclass
class Problem:
    task: str
    f: Expr
    variables: tuple[Symbol, ...]
    partials: list[Expr]
    equations: list[Equation] | None = None
    status: str = "ok"  # ok | none | infinite | no_closed_form
    points: list[Critical] = field(default_factory=list)

    @property
    def quadratic(self) -> bool:
        poly = self.f.as_poly(*self.variables)
        return poly is not None and poly.total_degree() == 2


# ---------- reading the input ----------


def _parse(input: dict) -> Problem:
    task = input.get("task", "two")
    if task not in ("two", "one"):
        raise InvalidInput("sc.error.task", field="task")
    f = parse_expression(str(input.get("f", "")), DECISION_NAMES, field="f")
    used = {s.name for s in f.free_symbols}
    if not used:
        raise InvalidInput("sc.error.constant", field="f")
    if task == "one":
        if len(used) != 1:
            raise InvalidInput("sc.error.one_variable", field="f")
        names: tuple[str, ...] = tuple(used)
    else:
        names = next((family for family in FAMILIES if used <= set(family)), ())
        if not names:
            raise InvalidInput("sc.error.variables", field="f")
    variables = tuple(Symbol(name, real=True) for name in names)
    poly = f.as_poly(*variables)
    if poly is not None:
        if poly.total_degree() > MAX_DEGREE:
            raise InvalidInput("sc.error.degree", field="f")
        if not all(c.is_Rational for c in poly.coeffs()):
            raise InvalidInput("sc.error.coefficients", field="f")
    partials = [_tidy(diff(f, v)) for v in variables]
    problem = Problem(task, f, variables, partials)
    _solve(problem)
    return problem


# ---------- the mathematics (exact) ----------


def _tidy(expr: Expr) -> Expr:
    expr = expand(expr)
    return expr if expr.free_symbols else radsimp(expr)


def _sign(expr: Expr) -> int:
    if expr.is_zero:
        return 0
    if expr.is_positive:
        return 1
    if expr.is_negative:
        return -1
    number = N(expr, 50)
    if Abs(number) < Rational(1, 10**35):
        return 0
    return 1 if number > 0 else -1


def _equation(partial: Expr, variables: tuple[Symbol, ...]) -> Equation | None:
    """The polynomial equation with the same solutions as `partial = 0`, or None."""
    if partial == 0:
        return Equation(Integer(0), False, False)
    numerator, denominator = fraction(factor(together(partial)))
    factors = Mul.make_args(numerator)
    kept, exponential = [], False
    for part in factors:
        base, _ = part.as_base_exp()
        if isinstance(part, exp) or isinstance(base, exp):
            exponential = True
        else:
            kept.append(part)
    expr = Mul(*kept)
    poly = expr.as_poly(*variables)
    if poly is None or not all(c.is_Rational for c in poly.coeffs()) or poly.total_degree() > MAX_DEGREE:
        return None
    below = [part for part in Mul.make_args(denominator) if not isinstance(part.as_base_exp()[0], exp) and not isinstance(part, exp)]
    exponential = exponential or len(below) < len(Mul.make_args(denominator))
    return Equation(expr, exponential, any(part.free_symbols for part in below))


def _real_solutions(equations: list[Expr], variables: tuple[Symbol, ...]) -> tuple[str, list[tuple[Expr, ...]]]:
    """The real solutions of a polynomial system, or why they cannot be given."""
    nonzero = [e for e in equations if e != 0]
    if not nonzero:
        return "infinite", []
    basis = groebner(nonzero, *variables, order="lex")
    if list(basis.exprs) == [1]:
        return "none", []
    if not basis.is_zero_dimensional:
        return "infinite", []
    try:
        found = solve_poly_system(nonzero, *variables)
    except Exception:  # noqa: BLE001 - SymPy raises several kinds of errors here
        return "no_closed_form", []
    eliminant = next(e for e in basis.exprs if e.free_symbols <= {variables[-1]})
    last = {solution[-1] for solution in found or []}
    if len(last) < Poly(eliminant, variables[-1]).sqf_part().degree():
        return "no_closed_form", []
    out: list[tuple[Expr, ...]] = []
    for solution in found or []:
        if any(c.has(CRootOf) for c in solution):
            return "no_closed_form", []
        if any(abs(N(c, 40).as_real_imag()[1]) > Rational(1, 10**25) for c in solution):
            continue
        # A real number that can only be written with complex radicals is not an answer for a student.
        if any(c.has(I) or c.count_ops() > 14 for c in solution):
            return "no_closed_form", []
        point = tuple(radsimp(c) for c in solution)
        if point not in out:
            out.append(point)
    out.sort(key=lambda p: [float(N(c)) for c in p])
    return ("ok" if out else "none"), out


def _defined(problem: Problem, point: tuple[Expr, ...]) -> bool:
    """True when the function and its derivatives exist at the point."""
    at = dict(zip(problem.variables, point, strict=True))
    for part in problem.f.atoms(log):
        argument = part.args[0].subs(at)
        if _sign(argument) <= 0:
            return False
    for expr in (problem.f, *problem.partials):
        _, denominator = fraction(together(expr))
        if denominator.subs(at) == 0:
            return False
    return True


def _solve(problem: Problem) -> None:
    f, variables = problem.f, problem.variables
    # Trigonometric functions and absolute values have solutions the page cannot list.
    if any(not isinstance(g, (exp, log)) for g in f.atoms(Function)):
        problem.status = "no_closed_form"
        return
    equations = [_equation(p, variables) for p in problem.partials]
    if any(e is None for e in equations):
        problem.status = "no_closed_form"
        return
    problem.equations = equations
    status, points = _real_solutions([e.expr for e in equations], variables)
    if status == "ok":
        points = [p for p in points if _defined(problem, p)]
        status = "ok" if points else "none"
    problem.status = status
    for n, point in enumerate(points):
        critical = Critical(point, f"M_{{{n + 1}}}" if problem.task == "two" else "")
        at = dict(zip(variables, point, strict=True))
        critical.value = _tidy(f.subs(at))
        if problem.task == "two":
            r, s, t = (_tidy(diff(f, a, b).subs(at)) for a, b in ((variables[0], variables[0]), (variables[0], variables[1]), (variables[1], variables[1])))
            critical.det = _tidy(r * t - s * s)
            critical.trace = _tidy(r + t)
            sign = _sign(critical.det)
            critical.nature = "saddle" if sign < 0 else "unknown" if sign == 0 else "min" if _sign(critical.trace) > 0 else "max"
        else:
            critical.second = _tidy(diff(f, variables[0], 2).subs(at))
            sign = _sign(critical.second)
            if sign:
                critical.nature = "min" if sign > 0 else "max"
        problem.points.append(critical)
    if problem.task == "one":
        for critical in problem.points:
            if not critical.nature:
                left, right = _around(problem, critical.point[0])
                signs = tuple(_sign(problem.partials[0].subs(variables[0], at)) for at in (left, right))
                critical.nature = "min" if signs == (-1, 1) else "max" if signs == (1, -1) else "none"


def _around(problem: Problem, x0: Expr) -> tuple[Expr, Expr]:
    """A test point on each side of `x0`, closer to it than any other place where `f'` may change sign."""
    x = problem.variables[0]
    special = [c.point[0] for c in problem.points]
    denominators = [fraction(together(problem.partials[0]))[1], *(part.args[0] for part in problem.f.atoms(log))]
    for expr in denominators:
        poly = expr.as_poly(x)
        if poly is not None and poly.degree() > 0:
            special += [r for r in poly.real_roots()]
    gaps = [abs(float(N(other)) - float(N(x0))) for other in special if abs(float(N(other)) - float(N(x0))) > 1e-9]
    step = Integer(1)
    while gaps and float(step) >= min(gaps):
        step /= 2
    return x0 - step, x0 + step


# ---------- notation ----------


def _label(symbol: Symbol) -> str:
    return symbol.name if len(symbol.name) == 1 else f"{symbol.name[0]}_{symbol.name[1:]}"


def _cases(equations: list[str]) -> str:
    rows = r" \\ ".join(rf"{equation} & ({n + 1})" for n, equation in enumerate(equations))
    return rf"\begin{{cases}} {rows} \end{{cases}}"


def _with_decimal(value: Expr, decimals: int, locale: str) -> str | None:
    decimal = decimal_latex(value, decimals, locale)
    if decimal is None:
        return None
    return rf"{to_latex(value, locale)} {'=' if decimal[1] else APPROX} {decimal[0]}"


def _substituted(problem: Problem, point: tuple[Expr, ...]) -> str | None:
    """`f(M)` with each variable replaced by its coordinate, term by term (polynomials only)."""
    poly = problem.f.as_poly(*problem.variables)
    if poly is None:
        return None
    pieces = []
    for powers, coefficient in poly.terms():
        factors = [par(point[i]) if power == 1 else rf"{par(point[i])}^{{{power}}}" for i, power in enumerate(powers) if power]
        size = abs(coefficient)
        if size != 1 or not factors:
            factors.insert(0, to_latex(size))
        sign = "-" if coefficient < 0 else "+" if pieces else ""
        pieces.append(f"{sign} {r' \times '.join(factors)}".strip())
    return " ".join(pieces)


def _value_at(step: Step, problem: Problem, critical: Critical, head: str) -> str:
    body = _substituted(problem, critical.point)
    middle = f"{body} = " if body and body != to_latex(critical.value) else ""
    return step.value(critical.value, "sc_value", derivation=f"{head} = {middle}{to_latex(critical.value)}")


# ---------- solving the system, explained ----------


def _solutions_of(step: Step, variable: Symbol, expr: Expr) -> list[Expr]:
    """Writes `expr = 0` in the single `variable`, factorised, and its real solutions."""
    v = to_latex(variable)
    factored = factor(expr)
    links = [f"{to_latex(expr)} = 0"]
    if to_latex(factored) != to_latex(expr):
        links.append(f"{to_latex(factored)} = 0")
    step.add(math(r" \ \Longleftrightarrow\ ".join(links)))
    _, roots = _real_solutions([expr], (variable,))
    values = [r[0] for r in roots]
    if values:
        step.add(paragraph("sc.system.roots", count=plain(len(values)), list=tex(r",\ \ ".join(f"{v} = {to_latex(r)}" for r in values))))
    else:
        step.add(paragraph("sc.system.no_root", variable=tex(v)))
    if any(f.as_poly(variable).degree() == 2 and Poly(f, variable).discriminant() < 0 for f, _ in factor_list(expr)[1] if f.has(variable)):
        step.add(paragraph("sc.system.no_real_factor"))
    return values


def _linear(step: Step, variables: tuple[Symbol, ...], exprs: list[Expr]) -> None:
    """A 2 × 2 linear system with a unique solution, solved by substitution."""
    rows = []
    for expr in exprs:
        poly = expr.as_poly(*variables)
        a, b, k = (poly.coeff_monomial(m) for m in ((1, 0), (0, 1), (0, 0)))
        rows.append((a, b, -k))
    sides = [f"{to_latex(a * variables[0] + b * variables[1])} = {to_latex(c)}" for a, b, c in rows]
    step.add(paragraph("sc.system.linear"), math(_cases(sides)))
    single = next(((i, v) for i in range(2) for v in range(2) if rows[i][v] != 0 and rows[i][1 - v] == 0), None)
    if single is None:
        i, v = next(((i, v) for i in range(2) for v in (1, 0) if abs(rows[i][v]) == 1), (0, 1 if rows[0][1] != 0 else 0))
    else:
        i, v = single
    other, j = 1 - v, 1 - i
    solved = expand((rows[i][2] - rows[i][other] * variables[other]) / rows[i][v])
    step.add(paragraph("sc.system.express", equation=tex(f"({i + 1})"), variable=tex(variables[v])))
    step.add(math(rf"{to_latex(variables[v])} = {to_latex(solved)}"))
    replaced = expand(rows[j][v] * solved + rows[j][other] * variables[other])
    target = rows[j][2]
    constant = replaced.subs(variables[other], 0)
    slope = replaced.coeff(variables[other])
    first = (target - constant) / slope
    step.add(paragraph("sc.system.substitute", equation=tex(f"({j + 1})")))
    chain = [f"{to_latex(replaced)} = {to_latex(target)}", f"{to_latex(slope * variables[other])} = {to_latex(target - constant)}", f"{to_latex(variables[other])} = {to_latex(first)}"]
    step.add(math(r" \ \Longrightarrow\ ".join(c for n, c in enumerate(chain) if n == 0 or chain[n - 1] != c)))
    if single is None:
        value = solved.subs(variables[other], first)
        step.add(paragraph("sc.system.back"))
        step.add(math(rf"{to_latex(variables[v])} = {to_latex(value)}"))


def _explain_system(step: Step, problem: Problem) -> None:
    variables = problem.variables
    equations = problem.equations
    exprs = [e.expr for e in equations]
    shown = [f"{to_latex(p)} = 0" for p in problem.partials]
    step.add(math(_cases(shown)))
    if any(e.exponential for e in equations):
        step.add(paragraph("sc.system.exponential"))
    if any(e.denominator for e in equations):
        step.add(paragraph("sc.system.denominator"))
    if any(e.exponential or e.denominator for e in equations):
        step.add(math(_cases([f"{to_latex(e)} = 0" for e in exprs])))
    if any(e == 0 for e in exprs):
        return

    polys = [e.as_poly(*variables) for e in exprs]
    if all(p.total_degree() == 1 for p in polys):
        if polys[0].coeff_monomial((1, 0)) * polys[1].coeff_monomial((0, 1)) != polys[0].coeff_monomial((0, 1)) * polys[1].coeff_monomial((1, 0)):
            _linear(step, variables, exprs)
        return

    # Each equation in its own variable.
    own = [e.free_symbols for e in exprs]
    if all(len(s) == 1 for s in own) and own[0] != own[1]:
        step.add(paragraph("sc.system.separate"))
        for expr, symbols in zip(exprs, own, strict=True):
            _solutions_of(step, next(iter(symbols)), expr)
        return

    # One equation gives a variable in terms of the other.
    for i in range(2):
        for v in (1, 0):
            poly = exprs[i].as_poly(variables[v])
            if poly is None or poly.degree() != 1:
                continue
            leading = poly.LC()
            if leading.free_symbols:
                continue
            u = variables[1 - v]
            solved = expand(-poly.nth(0) / leading)
            replaced = expand(exprs[1 - i].subs(variables[v], solved))
            if replaced == 0:
                continue
            step.add(paragraph("sc.system.express", equation=tex(f"({i + 1})"), variable=tex(variables[v])))
            step.add(math(rf"{to_latex(variables[v])} = {to_latex(solved)}"))
            step.add(paragraph("sc.system.substitute", equation=tex(f"({2 - i})")))
            if not replaced.free_symbols:
                step.add(math(f"{to_latex(replaced)} = 0"))
                return
            roots = _solutions_of(step, u, replaced)
            if roots:
                step.add(paragraph("sc.system.back_each"))
                for root in roots:
                    step.add(math(rf"{to_latex(u)} = {to_latex(root)} \ \Longrightarrow\ {to_latex(variables[v])} = {to_latex(radsimp(solved.subs(u, root)))}"))
            return

    factors = [[g for g, _ in factor_list(e)[1]] for e in exprs]
    if all(g.as_poly(*variables).total_degree() == 1 for group in factors for g in group):
        _cases_of_factors(step, variables, exprs, factors)
    elif not _combination(step, variables, exprs):
        step.add(paragraph("sc.system.solved"))


def _cases_of_factors(step: Step, variables: tuple[Symbol, ...], exprs: list[Expr], factors: list[list[Expr]]) -> None:
    """Both equations are products of first-degree factors: one small system per pair of factors."""
    step.add(paragraph("sc.system.factor"))
    step.add(math(_cases([f"{to_latex(factor(e))} = 0" for e in exprs])))
    step.add(paragraph("sc.system.cases"))
    for first in factors[0]:
        for second in factors[1]:
            system = rf"\begin{{cases}} {to_latex(first)} = 0 \\ {to_latex(second)} = 0 \end{{cases}}"
            status, found = _real_solutions([first, second], variables)
            if status == "ok":
                values = r",\ ".join(f"{to_latex(v)} = {to_latex(c)}" for v, c in zip(variables, found[0], strict=True))
                step.add(math(rf"{system} \ \Longrightarrow\ {values}"))
            elif status == "none":
                step.add(paragraph("sc.system.case_none", system=tex(system)))


def _combination(step: Step, variables: tuple[Symbol, ...], exprs: list[Expr]) -> bool:
    """The sum or the difference of the two equations splits into first-degree factors (symmetric systems)."""
    for operation, combined in (("-", expand(exprs[0] - exprs[1])), ("+", expand(exprs[0] + exprs[1]))):
        if not combined.free_symbols:
            continue
        parts = [g for g, _ in factor_list(combined)[1]]
        if not all(g.as_poly(*variables).total_degree() == 1 for g in parts):
            continue
        step.add(paragraph("sc.system.combine", operation=tex(f"(1) {operation} (2)")))
        step.add(math(f"{to_latex(factor(combined))} = 0"))
        for part in parts:
            v = 1 if part.coeff(variables[1]) != 0 else 0
            u = variables[1 - v]
            poly = part.as_poly(variables[v])
            solved = expand(-poly.nth(0) / poly.LC())
            step.add(paragraph("sc.system.case", relation=tex(f"{to_latex(variables[v])} = {to_latex(solved)}")))
            replaced = expand(exprs[0].subs(variables[v], solved))
            if not replaced.free_symbols:
                replaced = expand(exprs[1].subs(variables[v], solved))
            if not replaced.free_symbols:
                if replaced != 0:
                    step.add(paragraph("sc.system.impossible", equation=tex(f"{to_latex(replaced)} = 0")))
                continue
            for root in _solutions_of(step, u, replaced):
                step.add(math(rf"{to_latex(u)} = {to_latex(root)} \ \Longrightarrow\ {to_latex(variables[v])} = {to_latex(radsimp(solved.subs(u, root)))}"))
        return True
    return False


# ---------- the drawing ----------


def _figure(problem: Problem, values: list[str]) -> dict:
    x, y = problem.variables
    xs = [Rational(round(float(N(c.point[0])) * 100), 100) for c in problem.points]
    ys = [Rational(round(float(N(c.point[1])) * 100), 100) for c in problem.points]
    half = max(max(xs) - min(xs), max(ys) - min(ys)) * Rational(3, 4) + 2
    window = {
        axis: (middle - half, middle + half)
        for axis, middle in (("x", (max(xs) + min(xs)) / 2), ("y", (max(ys) + min(ys)) / 2))
    }
    grid = sample(problem.f, x, y, window)
    known = sorted(v for v in grid["values"] if v is not None)
    levels = []
    if known:
        levels = [known[int(q * (len(known) - 1))] for q in (0.04, 0.12, 0.25, 0.42, 0.62, 0.85)]
        # The level curve through a saddle point shows its crossing branches.
        levels += [float(N(c.value)) for c in problem.points if c.nature == "saddle"]
        levels = sorted({float(f"{v:.6g}") for v in levels})
    points = [
        {"x": N(c.point[0]), "y": N(c.point[1]), "role": "optimum" if c.nature in ("min", "max") else "point", "label": c.name.replace("{", "").replace("}", ""), "value": value}
        for c, value in zip(problem.points, values, strict=True)
    ]
    return plot("sc.figure", window, _label(x), _label(y), contours=[{"grid": grid, "levels": levels, "role": "level"}], points=points)


# ---------- the explanation ----------


def _decimals(critical: Critical, problem: Problem, rounding: int, locale: str) -> list[str]:
    out = []
    for name, value in [*((to_latex(v), c) for v, c in zip(problem.variables, critical.point, strict=True)), (None, critical.value)]:
        decimal = _with_decimal(value, rounding, locale)
        if decimal:
            head = name or (f"f({critical.name})" if critical.name else f"f({to_latex(critical.point[0])})")
            out.append(f"{head} = {decimal}")
    return out


def _dead_end(trace: Trace, step: Step, problem: Problem) -> None:
    step.add(result(f"sc.dead.{problem.status}", tone="rejected"))
    trace.conclusion = [result(f"sc.conclusion.{problem.status}", tone="rejected")]


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    locale = options.get("locale", "fr")
    rounding = int(options.get("rounding", 2))
    trace = Trace(PAGE, {"task": problem.task, "f": str(input.get("f", ""))}, locale)
    trace.summary = {
        "task": problem.task, "status": problem.status, "variables": [v.name for v in problem.variables],
        "points": [{"name": c.name, "point": [srepr(v) for v in c.point], "nature": c.nature, "value": srepr(c.value)} for c in problem.points],
    }
    (_explain_two if problem.task == "two" else _explain_one)(trace, problem, rounding)
    return trace.to_dict()


def _explain_two(trace: Trace, problem: Problem, rounding: int) -> None:
    variables = problem.variables
    args = derivees.arguments(variables)
    trace.intro = [paragraph("sc.intro.two"), math(rf"f{args} = {to_latex(problem.f)}")]
    critical_phase = trace.phase("critical", "sc.phase.critical")

    gradient_step = trace.step("sc.gradient", critical_phase)
    gradient_step.title = text("sc.step.gradient")
    derivees.gradient(gradient_step, problem.f, variables)
    trace.questions.append({
        "id": "gradient", "kind": "sc.gradient", "stepId": gradient_step.id, "answerType": "expressions", "decomposes": False, "prompt": text("sc.q.gradient"),
        "options": [{"id": key, "latex": f"f'_{{{to_latex(v)}}}"} for key, v in zip(("x", "y"), variables, strict=True)],
    })

    system = trace.step("sc.system", critical_phase)
    system.title = text("sc.step.system")
    system.concept("point-critique")
    system.add(paragraph("sc.system.intro"))
    if problem.equations is not None:
        _explain_system(system, problem)
    if problem.status != "ok":
        _dead_end(trace, system, problem)
        return

    coordinates = []
    for c in problem.points:
        ids = [system.value(v, "sc_coordinate", derivation=rf"{to_latex(s)} = {to_latex(v)}") for s, v in zip(variables, c.point, strict=True)]
        coordinates.append(ids)
        system.add(math(rf"{c.name}\ {point_latex([trace.ref(i) for i in ids])}", ids))
    names = r",\ ".join(c.name for c in problem.points)
    system.add(paragraph("sc.system.count", count=plain(len(problem.points)), list=tex(names)))
    trace.questions.append({
        "id": "point", "kind": "sc.point", "stepId": system.id, "answerType": "expressions", "decomposes": False, "prompt": text("sc.q.point"),
        "options": [{"id": key, "latex": to_latex(v)} for key, v in zip(("x", "y"), variables, strict=True)],
    })

    nature_phase = trace.phase("nature", "sc.phase.nature")
    hessian_step = trace.step("sc.hessian", nature_phase)
    hessian_step.title = text("sc.step.hessian")
    grid = derivees.hessian(hessian_step, problem.f, variables)

    nature = trace.step("sc.nature", nature_phase)
    nature.title = text("sc.step.nature")
    nature.concept("extremum-local", "point-selle", "trace-matrice")
    nature.add(paragraph("sc.nature.intro"))
    value_ids, children = [], []
    for c, ids in zip(problem.points, coordinates, strict=True):
        child = nature.child("sc.point")
        child.title = text("sc.point.title", name=tex(c.name), point=tex(point_latex(c.point)))
        numeric = derivees.hessian_at(child, grid, variables, c.point)
        det_id = determinant.explain(child, numeric, r"\det(H)")
        r, t = numeric.rows[0][0], numeric.rows[1][1]
        trace_id = child.value(c.trace, "sc_trace", derivation=rf"{to_latex(r)} + {par(t)} = {to_latex(c.trace)}")
        child.add(math(rf"\operatorname{{Tr}}(H) = {numeric.ref(0, 0)} + {numeric.ref(1, 1, True)} = {trace.ref(trace_id)}", [trace_id]))
        child.add(paragraph(f"sc.verdict.{c.nature}", det=val(det_id), trace=val(trace_id), name=tex(c.name)))
        value_id = _value_at(child, problem, c, f"f{point_latex(c.point)}")
        value_ids.append(value_id)
        child.add(math(rf"f({c.name}) = f{point_latex(c.point)} = {trace.ref(value_id)}", [value_id]))
        children.append(child)
    nature.add(paragraph("sc.nature.below"))

    drawing = trace.step("sc.drawing", nature_phase)
    drawing.title = text("sc.step.drawing")
    drawing.concept("ligne-de-niveau")
    drawing.add(paragraph("sc.drawing.intro"))
    drawing.add(_figure(problem, value_ids))

    for c, value_id in zip(problem.points, value_ids, strict=True):
        trace.conclusion.append(result(f"sc.conclusion.{c.nature}", name=tex(c.name), point=tex(point_latex(c.point)), value=val(value_id)))
    _global_remark(trace, problem)
    for c in problem.points:
        parts = _decimals(c, problem, rounding, trace.locale)
        if parts:
            trace.conclusion.append(paragraph("sc.conclusion.decimal", name=tex(c.name), list=tex(r",\quad ".join(parts))))
    trace.summary["points"] = [{**entry, "det": srepr(c.det), "trace": srepr(c.trace)} for entry, c in zip(trace.summary["points"], problem.points, strict=True)]

    n = _asked(problem)
    c, child = problem.points[n], children[n]
    where = {"name": tex(c.name), "point": tex(point_latex(c.point))}
    trace.questions.append({
        "id": "det", "kind": "sc.det", "stepId": child.id, "answerType": "expressions", "decomposes": False, "prompt": text("sc.q.det", **where),
        "options": [{"id": "det", "key": "sc.answer.det"}, {"id": "trace", "key": "sc.answer.trace"}],
    })
    trace.questions.append({
        "id": "nature", "kind": "sc.nature", "stepId": child.id, "answerType": "choice", "decomposes": False, "prompt": text("sc.q.nature", **where),
        "options": [{"id": kind, "key": f"sc.choice.{kind}"} for kind in ("min", "max", "saddle", "unknown")],
    })
    trace.questions.append({"id": "value", "kind": "sc.value", "stepId": child.id, "answerType": "expression", "decomposes": False, "prompt": text("sc.q.value", **where)})


def _asked(problem: Problem) -> int:
    """The point the checkpoints ask about: the first extremum, otherwise the first critical point."""
    return next((n for n, c in enumerate(problem.points) if c.nature in ("min", "max")), 0)


def _global_remark(trace: Trace, problem: Problem) -> None:
    if problem.quadratic and len(problem.points) == 1 and problem.points[0].nature in ("min", "max"):
        trace.conclusion.append(callout("remark", f"sc.global.{problem.points[0].nature}"))


def _explain_one(trace: Trace, problem: Problem, rounding: int) -> None:
    (x,) = problem.variables
    v = to_latex(x)
    first = problem.partials[0]
    second = _tidy(diff(problem.f, x, 2))
    trace.intro = [paragraph("sc.intro.one"), math(rf"f({v}) = {to_latex(problem.f)}")]
    critical_phase = trace.phase("critical", "sc.phase.critical")

    derivative = trace.step("sc.derivative", critical_phase)
    derivative.title = text("sc.step.derivative")
    first_id = derivative.value(first, "sc_derivative", derivation=rf"f'({v}) = {to_latex(first)}")
    derivative.add(paragraph("sc.derivative.intro"), math(rf"f'({v}) = {trace.ref(first_id)}", [first_id]))
    trace.questions.append({"id": "derivative", "kind": "sc.derivative", "stepId": derivative.id, "answerType": "expression", "decomposes": False, "prompt": text("sc.q.derivative")})

    zeros = trace.step("sc.zeros", critical_phase)
    zeros.title = text("sc.step.zeros")
    zeros.concept("point-critique")
    zeros.add(paragraph("sc.zeros.intro"))
    if problem.equations is not None:
        equation = problem.equations[0]
        if equation.exponential:
            zeros.add(math(f"{to_latex(first)} = 0"), paragraph("sc.system.exponential"))
        if equation.denominator:
            zeros.add(math(f"{to_latex(first)} = 0"), paragraph("sc.system.denominator"))
        if equation.expr.free_symbols:
            _solutions_of(zeros, x, equation.expr)
        else:
            zeros.add(math(f"{to_latex(equation.expr)} = 0"))
    if problem.status != "ok":
        _dead_end(trace, zeros, problem)
        return
    trace.questions.append({"id": "point", "kind": "sc.point1", "stepId": zeros.id, "answerType": "expression", "decomposes": False, "prompt": text("sc.q.point1", variable=tex(v))})

    nature_phase = trace.phase("nature", "sc.phase.nature")
    second_step = trace.step("sc.second", nature_phase)
    second_step.title = text("sc.step.second")
    second_step.concept("derivee-seconde")
    second_id = second_step.value(second, "sc_second", derivation=rf"f''({v}) = {to_latex(second)}")
    second_step.add(paragraph("sc.second.intro"), math(rf"f''({v}) = {trace.ref(second_id)}", [second_id]))

    nature = trace.step("sc.nature", nature_phase)
    nature.title = text("sc.step.nature")
    nature.concept("extremum-local")
    nature.add(paragraph("sc.nature.intro1"))
    value_ids, children = [], []
    for c in problem.points:
        x0 = c.point[0]
        child = nature.child("sc.point")
        child.title = text("sc.point.title1", value=tex(f"{v} = {to_latex(x0)}"))
        at_id = child.value(c.second, "sc_second", derivation=rf"f''({to_latex(x0)}) = {to_latex(c.second)}")
        child.add(math(rf"f''({to_latex(x0)}) = {trace.ref(at_id)}", [at_id]))
        if c.second != 0 and _sign(c.second) != 0:
            child.add(paragraph(f"sc.verdict1.{c.nature}", value=val(at_id)))
        else:
            child.add(paragraph("sc.verdict1.zero"))
            signs = []
            for at in _around(problem, x0):
                slope = _tidy(first.subs(x, at))
                slope_id = child.value(slope, "sc_derivative", derivation=rf"f'({to_latex(at)}) = {to_latex(slope)}")
                relation = ">" if _sign(slope) > 0 else "<"
                child.add(math(rf"f'({to_latex(at)}) = {trace.ref(slope_id)} {relation} 0", [slope_id]))
                signs.append(slope_id)
            child.add(paragraph(f"sc.change.{c.nature}", value=tex(f"{v} = {to_latex(x0)}")))
        value_id = _value_at(child, problem, c, f"f({to_latex(x0)})")
        value_ids.append(value_id)
        child.add(math(rf"f({to_latex(x0)}) = {trace.ref(value_id)}", [value_id]))
        children.append(child)
    nature.add(paragraph("sc.nature.below"))

    for c, value_id in zip(problem.points, value_ids, strict=True):
        trace.conclusion.append(result(f"sc.conclusion1.{c.nature}", point=tex(f"{v} = {to_latex(c.point[0])}"), value=val(value_id)))
    _global_remark(trace, problem)
    for c in problem.points:
        parts = _decimals(c, problem, rounding, trace.locale)
        if parts:
            trace.conclusion.append(paragraph("sc.conclusion.decimal1", list=tex(r",\quad ".join(parts))))

    n = _asked(problem)
    c, child = problem.points[n], children[n]
    where = {"point": tex(f"{v} = {to_latex(c.point[0])}")}
    trace.questions.append({"id": "second", "kind": "sc.second", "stepId": child.id, "answerType": "expression", "decomposes": False, "prompt": text("sc.q.second", **where)})
    trace.questions.append({
        "id": "nature", "kind": "sc.nature", "stepId": child.id, "answerType": "choice", "decomposes": False, "prompt": text("sc.q.nature1", **where),
        "options": [{"id": kind, "key": f"sc.choice.{kind}"} for kind in ("min", "max", "none")],
    })
    trace.questions.append({"id": "value", "kind": "sc.value", "stepId": child.id, "answerType": "expression", "decomposes": False, "prompt": text("sc.q.value1", **where)})


# ---------- practice ----------


def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    if wrong:
        out["wrong"] = wrong
    return out


def _same(a: Expr, b: Expr) -> bool:
    difference = expand(a - b)
    return difference == 0 or (not difference.free_symbols and _sign(difference) == 0) or together(difference).equals(0) is True


def _typed(raw: object, where: str, variables: tuple[Symbol, ...] = ()) -> Expr:
    return parse_expression(str(raw or ""), field=where, names={v.name: v for v in variables})


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (accepted, with a note), or `incorrect`."""
    problem = _parse(context)
    values = answer.get("values", {}) or {}
    asked = problem.points[_asked(problem)] if problem.points else None

    if kind == "sc.gradient":
        given = [_typed(values.get(key), f"values.{key}", problem.variables) for key in ("x", "y")]
        wrong = [key for key, g, expected in zip(("x", "y"), given, problem.partials, strict=True) if not _same(g, expected)]
        if not wrong:
            return _verdict("correct")
        swapped = _same(given[0], problem.partials[1]) and _same(given[1], problem.partials[0])
        return _verdict("incorrect", "sc.check.gradient.swapped" if swapped else "sc.check.gradient", wrong)

    if kind == "sc.derivative":
        given = _typed(answer.get("value"), "value", problem.variables)
        return _verdict("correct") if _same(given, problem.partials[0]) else _verdict("incorrect", "sc.check.derivative")

    if kind == "sc.point":
        given = tuple(_typed(values.get(key), f"values.{key}") for key in ("x", "y"))
        if any(all(_same(a, b) for a, b in zip(given, c.point, strict=True)) for c in problem.points):
            return _verdict("correct")
        at = dict(zip(problem.variables, given, strict=True))
        half = any(_same(p.subs(at), Integer(0)) for p in problem.partials)
        return _verdict("incorrect", "sc.check.point.one" if half else "sc.check.point")

    if kind == "sc.point1":
        given = _typed(answer.get("value"), "value")
        return _verdict("correct") if any(_same(given, c.point[0]) for c in problem.points) else _verdict("incorrect", "sc.check.point1")

    if kind == "sc.det":
        given = {key: _typed(values.get(key), f"values.{key}") for key in ("det", "trace")}
        wrong = [key for key, expected in (("det", asked.det), ("trace", asked.trace)) if not _same(given[key], expected)]
        if not wrong:
            return _verdict("correct")
        return _verdict("incorrect", f"sc.check.{wrong[0]}" if len(wrong) == 1 else "sc.check.det_trace", wrong)

    if kind == "sc.second":
        given = _typed(answer.get("value"), "value")
        return _verdict("correct") if _same(given, asked.second) else _verdict("incorrect", "sc.check.second")

    if kind == "sc.nature":
        choice = str(answer.get("choice", ""))
        if not choice:
            raise InvalidInput("sc.check.no_choice", field="choice")
        if choice == asked.nature:
            return _verdict("correct")
        return _verdict("incorrect", f"sc.check.nature{'' if problem.task == 'two' else '1'}.{asked.nature}")

    if kind == "sc.value":
        given = _typed(answer.get("value"), "value")
        return _verdict("correct") if _same(given, asked.value) else _verdict("incorrect", "sc.check.value")

    raise InvalidInput("sc.check.unknown", field="kind")


# ---------- new exercises ----------


def _polynomial(terms: list[tuple[int, str]]) -> str:
    out = ""
    for coefficient, monomial in terms:
        if not coefficient:
            continue
        size = abs(coefficient)
        body = monomial if size == 1 and monomial else f"{size}{monomial}"
        out += (f" - {body}" if coefficient < 0 else f" + {body}") if out else (f"-{body}" if coefficient < 0 else body)
    return out


def _quadratic(rng: random.Random, level: int) -> str:
    while True:
        a, c = rng.randint(1, 1 if level <= 1 else 3), rng.randint(1, 1 if level <= 1 else 3)
        b = rng.choice((-1, 0, 1)) if level <= 1 else rng.choice((-3, -2, -1, 1, 2, 3, 4, 5))
        if level <= 1 and 4 * a * c - b * b <= 0:
            continue
        if level >= 2 and rng.random() < 0.35:
            a, c = -a, -c
        if 4 * a * c - b * b == 0:
            continue
        px, py = rng.randint(-3, 4), rng.randint(-3, 4)
        return _polynomial([(a, "x^2"), (b, "x*y"), (c, "y^2"), (-(2 * a * px + b * py), "x"), (-(b * px + 2 * c * py), "y"), (rng.randint(0, 12), "")])


def _cubic(rng: random.Random) -> str:
    """Two critical points: an extremum and a saddle point."""
    if rng.random() < 0.5:
        m = rng.randint(1, 3)
        return _polynomial([(1, "x^3"), (1, "y^3"), (-3 * m, "x*y"), (rng.randint(0, 9), "")])
    k, m, q = rng.randint(1, 3), rng.choice((-2, -1, 1, 2)), rng.randint(-3, 3)
    return _polynomial([(1, "x^3"), (m, "y^2"), (-3 * k * k, "x"), (-2 * m * q, "y"), (rng.randint(0, 9), "")])


def _single(rng: random.Random, level: int) -> str:
    if level <= 1:
        a, p = rng.choice((-3, -2, -1, 1, 2, 3)), rng.randint(-4, 5)
        return _polynomial([(a, "x^2"), (-2 * a * p, "x"), (rng.randint(0, 12), "")])
    # x^3 - 3/2 (p + q) x^2 + 3 p q x, with p + q even, has its critical points at p and q.
    p = rng.randint(-3, 3)
    q = p + rng.choice((-4, -2, 2, 4))
    if level == 2:
        return _polynomial([(1, "x^3"), (-3 * (p + q) // 2, "x^2"), (3 * p * q, "x"), (rng.randint(0, 9), "")])
    # x^4 - 4 p x^3 / ... : a flat point at 0 that is not an extremum, and a true one elsewhere.
    m = rng.choice((-2, -1, 1, 2))
    return _polynomial([(3, "x^4"), (-4 * m, "x^3"), (rng.randint(0, 9), "")])


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """An exercise with integer critical points. `single` is the function offered to the one-variable task."""
    rng = random.Random(seed)
    f = _cubic(rng) if level >= 3 else _quadratic(rng, level)
    return {"task": "two", "f": f, "single": _single(rng, level)}

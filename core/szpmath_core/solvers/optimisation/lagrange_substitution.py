"""The substitution method on the Lagrange page (SPEC §12.6): the constraint is solved for one variable,
which is replaced in the objective; the function of one variable is optimised and the other variable is
recovered. Offered with two variables when the constraint gives exactly one expression for one of them;
otherwise the trace says why and points to the Lagrangian. It shares the page id `lagrange`: `solve`,
`check` and `generate` of `lagrange.py` call this module for the input `method = "substitution"`.
"""

from __future__ import annotations

from dataclasses import dataclass

from sympy import (
    Expr,
    Interval,
    Poly,
    RootOf,
    Symbol,
    cancel,
    count_ops,
    diff,
    expand,
    oo,
    simplify,
    srepr,
    together,
)
from sympy import I as IMAGINARY
from sympy import solve as sympy_solve
from sympy.solvers.inequalities import solve_univariate_inequality

from ...errors import InvalidInput
from ...parsing import parse_expression
from ...printing import point_latex, to_latex
from ...trace.figures import cell, table, words
from ...trace.model import Trace, callout, math, paragraph, result, tex, text, val
from . import lagrange as base

PAGE = "lagrange"
PHI = r"\varphi"


@dataclass
class Isolation:
    kept: Symbol
    solved: Symbol
    expression: Expr  # the solved variable as a function of the kept one


@dataclass
class Candidate:
    t: Expr
    other: Expr
    value: Expr
    second: Expr
    nature: str  # max | min | unknown


@dataclass
class Reduction:
    status: str  # ok | none | infinite | no_closed_form
    phi: Expr
    derivative: Expr
    candidates: list[Candidate]


def isolate(problem: base.Problem) -> Isolation | str:
    """The variable to replace, or the reason why none can be: `branches`, `none`, `three_variables`."""
    if len(problem.variables) != 2:
        return "three_variables"
    equation = problem.g - problem.c
    x, y = problem.variables
    options: list[Isolation] = []
    reasons: set[str] = set()
    for kept, solved in ((x, y), (y, x)):
        if solved not in equation.free_symbols:
            continue
        try:
            found = sympy_solve(equation, solved)
        except Exception:  # noqa: BLE001 - SymPy gives up in many ways
            reasons.add("none")
            continue
        real = [s for s in found if not s.has(RootOf) and not s.has(IMAGINARY) and count_ops(s) <= base.MAX_SIZE]
        if len(real) == 1:
            options.append(Isolation(kept, solved, real[0]))
        else:
            reasons.add("branches" if len(real) > 1 else "none")

    def linear(option: Isolation) -> bool:
        poly = Poly(equation, option.solved) if equation.is_polynomial(option.solved) else None
        return poly is not None and poly.degree() == 1

    options.sort(key=lambda option: not linear(option))
    if options:
        return options[0]
    return "branches" if "branches" in reasons else "none"


def reduction(problem: base.Problem, isolation: Isolation) -> Reduction:
    t, u, h = isolation.kept, isolation.solved, isolation.expression
    phi = simplify(problem.f.subs(u, h))
    derivative = cancel(together(diff(phi, t)))
    if derivative == 0:
        return Reduction("infinite", phi, derivative, [])
    numerator = base._numer(derivative)
    try:
        roots = sympy_solve(numerator, t)
    except Exception:  # noqa: BLE001
        return Reduction("no_closed_form", phi, derivative, [])
    candidates: list[Candidate] = []
    second = diff(phi, t, 2)
    for root in roots:
        if root.has(RootOf) or count_ops(root) > base.MAX_SIZE:
            return Reduction("no_closed_form", phi, derivative, [])
        number = base._number(root)
        if abs(number.imag) > base.TOLERANCE:
            continue
        other = base._tidy(h.subs(t, root))
        if problem.positive and (number.real <= base.TOLERANCE or base._number(other).real <= base.TOLERANCE):
            continue
        if not problem.positive and abs(base._number(other).imag) > base.TOLERANCE:
            continue
        # A point where the denominator of the objective vanishes is not on the constraint.
        if not (problem.f.subs({t: root, u: other})).is_finite:
            continue
        value = base._tidy(problem.f.subs({t: root, u: other}))
        curvature = base._tidy(second.subs(t, root))
        size = base._number(curvature).real
        nature = "unknown" if abs(size) < base.TOLERANCE else "min" if size > 0 else "max"
        candidates.append(Candidate(root, other, value, curvature, nature))
    candidates.sort(key=lambda c: base._number(c.t).real)
    if not candidates:
        return Reduction("none", phi, derivative, [])
    return Reduction("ok", phi, derivative, candidates)


def _as_analysis(problem: base.Problem, isolation: Isolation, candidates: list[Candidate]) -> base.Analysis:
    """The same points as the Lagrangian finds, in the order of the variables (for the figure and the checks)."""
    points = []
    for c in candidates:
        coordinates = (c.t, c.other) if isolation.kept == problem.variables[0] else (c.other, c.t)
        points.append(base.Point(coordinates, base.Integer(0), c.value, 0))
    return base.Analysis("ok" if points else "none", points)


def _interval(h: Expr, t: Symbol) -> str | None:
    """The values of `t` that keep the other variable positive, written as an interval; None when it is not a simple one."""
    try:
        domain = solve_univariate_inequality(h > 0, t, relational=False, domain=Interval.open(0, oo))
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(domain, Interval):
        return None
    upper = r"+\infty" if domain.end == oo else to_latex(domain.end)
    left, right = (r"\left]", r"\right[") if domain.left_open and domain.right_open else (None, None)
    if left is None:
        return None
    return rf"{left}{to_latex(domain.start)} ; {upper}{right}"


def solve(problem: base.Problem, input: dict, options: dict) -> dict:
    locale = options.get("locale", "fr")
    echoed = {"f": str(input.get("f", "")), "constraint": str(input.get("constraint", "")), "convention": problem.convention, "positive": problem.positive, "method": "substitution"}
    trace = Trace(PAGE, echoed, locale)
    variables = problem.variables
    trace.intro = [paragraph("lag.sub.intro"), math(rf"{base._objective(problem)} = {to_latex(problem.f)} \qquad {to_latex(problem.g)} = {to_latex(problem.c)}")]
    if problem.positive:
        trace.intro.append(math(base._listed([f"{to_latex(v)} > 0" for v in variables])))

    first = trace.phase("reduce", "lag.sub.phase.reduce")
    constraint = trace.step("lag.sub_constraint", first)
    constraint.title = text("lag.sub.step.constraint")
    constraint.concept("contrainte", "substitution")
    constraint.add(paragraph("lag.sub.constraint.intro"))
    constraint.add(math(rf"{to_latex(problem.g)} = {to_latex(problem.c)}"))

    isolation = isolate(problem)
    if isinstance(isolation, str):
        step = trace.step("lag.sub_isolate", first)
        step.title = text("lag.sub.step.isolate.dead")
        step.concept("substitution")
        step.add(result(f"lag.sub.dead.{isolation}", tone="rejected"))
        step.add(callout("alternative", "lag.sub.dead.use_lagrange"))
        trace.summary = {"status": "not_offered", "reason": isolation, "points": []}
        trace.conclusion = [result("lag.sub.conclusion.not_offered", tone="rejected")]
        return trace.to_dict()

    t, u, h = isolation.kept, isolation.solved, isolation.expression
    kept_name = to_latex(t)
    solved_name = to_latex(u)
    step = trace.step("lag.sub_isolate", first)
    step.title = text("lag.sub.step.isolate", name=tex(solved_name))
    step.concept("substitution")
    step.add(paragraph("lag.sub.isolate.intro", name=tex(solved_name), other=tex(kept_name)))
    step.add(math(f"{solved_name} = {to_latex(h)}"))
    if problem.positive:
        interval = _interval(h, t)
        step.add(paragraph("lag.sub.domain", name=tex(solved_name), other=tex(kept_name)))
        step.add(math(base._listed([f"{kept_name} > 0", f"{to_latex(h)} > 0"])))
        if interval:
            step.add(math(rf"{kept_name} \in {interval}"))

    reduced = reduction(problem, isolation)
    substitute = trace.step("lag.sub_substitute", first)
    substitute.title = text("lag.sub.step.substitute")
    substitute.concept("substitution", "fonction-objectif")
    substitute.add(paragraph("lag.sub.substitute.intro", name=tex(solved_name)))
    substitute.add(math(_chain_phi(problem, isolation, reduced.phi)))

    second = trace.phase("optimise", "lag.sub.phase.optimise")
    derive = trace.step("lag.sub_derive", second)
    derive.title = text("lag.sub.step.derive")
    derive.concept("derivee", "point-critique")
    derive.add(paragraph("lag.sub.derive.intro"))
    derive.add(math(rf"{PHI}'({kept_name}) = {to_latex(reduced.derivative)}"))
    trace.questions.append({
        "id": "reduced", "kind": "lag.sub_reduced", "stepId": substitute.id, "answerType": "expression", "decomposes": False,
        "prompt": text("lag.sub.q.reduced", name=tex(kept_name)),
    })

    trace.summary = {
        "status": reduced.status, "method": "substitution", "kept": t.name, "solved": u.name, "phi": srepr(reduced.phi),
        "points": [],
    }
    if reduced.status != "ok":
        derive.add(result(f"lag.sub.reduced.{reduced.status}", tone="rejected"))
        trace.conclusion = [result(f"lag.sub.conclusion.{reduced.status}", tone="rejected")]
        return trace.to_dict()

    derive.add(paragraph("lag.sub.derive.solve"))
    derive.add(math(f"{to_latex(base._numer(reduced.derivative).factor())} = 0"))
    ids = [derive.value(c.t, "lag_coordinate", derivation=f"{kept_name} = {to_latex(c.t)}") for c in reduced.candidates]
    derive.add(math(base._listed([f"{kept_name} = {trace.ref(i)}" for i in ids]), ids))
    if problem.positive:
        derive.add(paragraph("lag.sub.derive.positive"))

    check = trace.step("lag.sub_second", second)
    check.title = text("lag.sub.step.second")
    check.concept("derivee-seconde")
    check.add(paragraph("lag.sub.second.intro"))
    check.add(math(rf"{PHI}''({kept_name}) = {to_latex(diff(reduced.phi, t, 2))}"))
    for k, c in enumerate(reduced.candidates):
        shown = base._tidy(diff(reduced.phi, t, 2).subs(t, c.t))
        sid = check.value(shown, "lag_second", derivation=rf"{PHI}''\left({to_latex(c.t)}\right) = {to_latex(shown)}")
        name = "" if len(reduced.candidates) == 1 else rf"\ (M_{{{k + 1}}})"
        check.add(math(rf"{PHI}''({trace.ref(ids[k])}) = {trace.ref(sid)}{name}", [ids[k], sid]))
        check.add(paragraph(f"lag.sub.second.{c.nature}", at=tex(f"{kept_name} = {to_latex(c.t)}")))

    third = trace.phase("back", "lag.sub.phase.back")
    back = trace.step("lag.sub_back", third)
    back.title = text("lag.sub.step.back", name=tex(solved_name))
    back.concept("substitution")
    back.add(paragraph("lag.sub.back.intro", name=tex(solved_name)))
    analysis = _as_analysis(problem, isolation, reduced.candidates)
    point_ids: list[list[str]] = []
    other_ids = []
    for k, c in enumerate(reduced.candidates):
        derivation = base._chain(f"{solved_name} = {to_latex(h)}", base._substituted(h, {t: c.t}), to_latex(c.other))
        other_ids.append(back.value(c.other, "lag_coordinate", derivation=derivation))
    for k, c in enumerate(reduced.candidates):
        coordinates = [ids[k], other_ids[k]] if t == variables[0] else [other_ids[k], ids[k]]
        point_ids.append(coordinates)
        back.add(math(rf"{base._point_name(analysis, k)}\ {point_latex([trace.ref(i) for i in coordinates])}", coordinates))

    value_step = trace.step("lag.sub_value", third)
    value_step.title = text("lag.step.value", name=tex(problem.name))
    value_step.concept("fonction-objectif")
    value_ids = []
    for k, point in enumerate(analysis.points):
        at = dict(zip(variables, point.coordinates, strict=True))
        value_ids.append(value_step.value(point.value, "objective_value", derivation=base._chain(f"{problem.name}{point_latex(point.coordinates)}", base._substituted(problem.f, at), to_latex(point.value))))
    if len(analysis.points) == 1:
        value_step.add(math(rf"{problem.name}{point_latex(analysis.points[0].coordinates)} = {trace.ref(value_ids[0])}", value_ids))
    else:
        value_step.add(paragraph("lag.value.compare", name=tex(problem.name)))
        rows = [
            [cell(rf"{base._point_name(analysis, k)}\ {point_latex([trace.ref(i) for i in point_ids[k]])}"), cell(trace.ref(value_ids[k]))]
            for k in range(len(analysis.points))
        ]
        numbers = [base._number(p.value).real for p in analysis.points]
        marks = [{"row": k, "role": "result"} for k, v in enumerate(numbers) if v in (max(numbers), min(numbers))]
        value_step.add(table([words("lag.table.point"), cell(base._objective(problem))], rows, marks))
    if len(variables) == 2:
        value_step.add(paragraph("lag.figure.intro"))
        value_step.add(base._figure(problem, analysis, value_ids))
    value_step.add(callout("alternative", "lag.sub.alternative"))

    best = base._best(analysis.points, problem)
    point = analysis.points[best]
    if len(analysis.points) == 1:
        trace.conclusion = [
            result("lag.sub.conclusion.single", name=tex(base._objective(problem)), point=tex(point_latex(point.coordinates)), value=val(value_ids[0])),
            paragraph(f"lag.sub.conclusion.nature.{reduced.candidates[0].nature}"),
        ]
    else:
        numbers = [base._number(p.value).real for p in analysis.points]
        low = numbers.index(min(numbers))
        if all(base._equal_values(p.value, point.value) for p in analysis.points):
            trace.conclusion = [result("lag.conclusion.same", name=tex(base._objective(problem)), top=val(value_ids[best]))]
        else:
            named = lambda target: tex(r",\ ".join(base._point_name(analysis, k) for k, p in enumerate(analysis.points) if base._equal_values(p.value, target.value)))
            trace.conclusion = [result(
                "lag.conclusion.several", name=tex(base._objective(problem)), high=named(point), top=val(value_ids[best]), low=named(analysis.points[low]), bottom=val(value_ids[low]),
            )]
        trace.conclusion.append(paragraph("lag.conclusion.several.note"))

    several = len(analysis.points) > 1
    trace.questions.append({
        "id": "critical", "kind": "lag.sub_critical", "stepId": derive.id, "answerType": "expression", "decomposes": False,
        "prompt": text("lag.sub.q.critical_any" if several else "lag.sub.q.critical", name=tex(kept_name)),
    })
    trace.questions.append({
        "id": "point", "kind": "lag.point", "stepId": back.id, "answerType": "expressions", "decomposes": False,
        "prompt": text("lag.q.point_any" if several else "lag.q.point"), "options": [{"id": v.name, "latex": to_latex(v)} for v in variables],
    })
    trace.questions.append({
        "id": "value", "kind": "lag.value", "stepId": value_step.id, "answerType": "expression", "decomposes": False,
        "prompt": text("lag.q.value_largest" if several else "lag.q.value", name=tex(base._objective(problem))),
    })
    trace.summary["points"] = [
        {"point": [srepr(c) for c in p.coordinates], "value": srepr(p.value), "nature": reduced.candidates[k].nature} for k, p in enumerate(analysis.points)
    ]
    trace.summary["best"] = best
    return trace.to_dict()


def _chain_phi(problem: base.Problem, isolation: Isolation, phi: Expr) -> str:
    t, u, h = isolation.kept, isolation.solved, isolation.expression
    name = to_latex(t)
    return base._chain(rf"{PHI}({name})", base._substituted(problem.f, {u: h}), to_latex(phi))


# ---------- practice ----------


def _typed(problem: base.Problem, isolation: Isolation, source: str, field: str) -> Expr:
    return parse_expression(source, field=field, names={isolation.kept.name: isolation.kept})


def check(kind: str, answer: dict, context: dict) -> dict:
    problem = base._parse(context)
    isolation = isolate(problem)
    if isinstance(isolation, str):
        raise InvalidInput("lag.check.unknown", field="kind")
    reduced = reduction(problem, isolation)
    if kind == "lag.sub_reduced":
        given = _typed(problem, isolation, str(answer.get("value", "")), "value")
        if base._equal_values(given, reduced.phi) or expand(simplify(given - reduced.phi)) == 0:
            return base._verdict("correct")
        return base._verdict("incorrect", "lag.sub.check.reduced")
    if reduced.status != "ok":
        raise InvalidInput("lag.check.unknown", field="kind")
    if kind == "lag.sub_critical":
        given = _typed(problem, isolation, str(answer.get("value", "")), "value")
        if any(base._equal_values(given, c.t) for c in reduced.candidates):
            return base._verdict("correct")
        return base._verdict("incorrect", "lag.sub.check.critical")
    raise InvalidInput("lag.check.unknown", field="kind")

"""Karush-Kuhn-Tucker conditions on the Lagrange page: outside the course (SPEC §12.6).

Two variables, one or two inequality constraints `g <= c` (a `>=` is turned into one), the goal `max`
or `min`. Every choice of active constraints is a case: the active ones become equalities with a
multiplier, the others have a zero multiplier. A case gives candidates; a candidate is kept when the
multipliers of the active constraints are not negative and the other constraints are respected. The
kept candidates are compared by their values. It shares the page id `lagrange`: `solve` and `check` of
`lagrange.py` call this module for the input `method = "kkt"`.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from types import SimpleNamespace

from sympy import Expr, Integer, Matrix, RootOf, Symbol, count_ops, diff, expand, srepr
from sympy import I as IMAGINARY
from sympy import solve as sympy_solve

from ...errors import InvalidInput
from ...parsing import DECISION_NAMES, parse_expression, parse_relation
from ...printing import point_latex, to_latex
from ...trace.figures import cell, plot, sample, table, words
from ...trace.model import Trace, callout, math, paragraph, result, tex, text, val
from . import lagrange as base

PAGE = "lagrange"
MU = r"\mu"
SLACK = 1e-12


@dataclass(frozen=True)
class Constraint:
    g: Expr
    c: Expr
    flipped: bool  # typed with >=
    typed: str  # LaTeX of the constraint as typed


@dataclass(frozen=True)
class Kkt:
    f: Expr
    goal: str  # max | min
    variables: tuple[Symbol, ...]
    constraints: tuple[Constraint, ...]
    name: str

    @property
    def s(self) -> int:
        return 1 if self.goal == "min" else -1


@dataclass
class Candidate:
    point: tuple[Expr, ...]
    multipliers: dict[int, Expr]  # active constraint index -> mu
    value: Expr
    case: int
    index: int


@dataclass
class Case:
    active: tuple[int, ...]
    status: str  # ok | no_solution | no_closed_form | infinite
    solutions: list[tuple[tuple[Expr, ...], dict[int, Expr], str, int | None]]  # point, multipliers, verdict, index concerned


# ---------- reading the input ----------


def _parse(input: dict) -> Kkt:
    goal = input.get("goal", "max")
    if goal not in ("max", "min"):
        raise InvalidInput("lag.kkt.error.goal", field="goal")
    f = parse_expression(str(input.get("f", "")), DECISION_NAMES, field="f")
    relations = []
    for field in ("constraint", "constraint2"):
        source = str(input.get(field, "")).strip()
        if source or field == "constraint":
            left, sign, right = parse_relation(source, DECISION_NAMES, field=field)
            if sign == "=":
                raise InvalidInput("lag.kkt.error.equality", field=field)
            relations.append((field, left, sign, right))
    used = {s.name for e in (f, *[e for _, left, _, right in relations for e in (left, right)]) for s in e.free_symbols}
    family = next((names for names in base.FAMILIES if used <= set(names)), None)
    if family is None:
        raise InvalidInput("lag.error.variables", field="f")
    names = tuple(n for n in family if n in used)
    if len(names) != 2:
        raise InvalidInput("lag.kkt.error.variables", field="f")
    variables = tuple(Symbol(n, real=True) for n in names)
    known = {Symbol(n, real=True): v for n, v in zip(names, variables, strict=True)}
    f = f.xreplace(known)
    if not f.free_symbols:
        raise InvalidInput("lag.error.constant_objective", field="f")
    constraints = []
    for field, left, sign, right in relations:
        left, right = left.xreplace(known), right.xreplace(known)
        # g <= c with c a number; a >= is multiplied by -1.
        difference = expand(left - right) if sign == "<=" else expand(right - left)
        g, constant = difference.as_independent(*variables, as_Add=True)[::-1]
        if not g.free_symbols:
            raise InvalidInput("lag.error.constant_constraint", field=field)
        c = -constant
        if not c.is_Rational:
            raise InvalidInput("lag.error.constant_value", field=field)
        constraints.append(Constraint(g, c, sign == ">=", rf"{to_latex(left)} {r'\geq' if sign == '>=' else r'\leq'} {to_latex(right)}"))
    for expr, field in [(f, "f"), *[(k.g, ("constraint", "constraint2")[n]) for n, k in enumerate(constraints)]]:
        base._checked(expr, variables, field)
    return Kkt(f, goal, variables, tuple(constraints), "f")


# ---------- the cases ----------


def _lagrangian(problem: Kkt, active: tuple[int, ...], mus: dict[int, Symbol]) -> Expr:
    return problem.f + problem.s * sum((mus[i] * (problem.constraints[i].g - problem.constraints[i].c) for i in active), Integer(0))


def _mus() -> dict[int, Symbol]:
    return {0: Symbol("mu_1", real=True), 1: Symbol("mu_2", real=True)}


def _solve_case(problem: Kkt, active: tuple[int, ...]) -> Case:
    variables = problem.variables
    mus = _mus()
    lagrangian = _lagrangian(problem, active, mus)
    unknowns = [*variables, *[mus[i] for i in active]]
    equations = [diff(lagrangian, v) for v in variables] + [problem.constraints[i].g - problem.constraints[i].c for i in active]
    equations = [base._numer(e) for e in equations if e != 0]
    if any(not e.free_symbols for e in equations):
        return Case(active, "no_solution", [])
    if not equations:
        return Case(active, "infinite", [])
    try:
        found = sympy_solve(equations, unknowns, dict=True)
    except Exception:  # noqa: BLE001
        return Case(active, "no_closed_form", [])
    out = []
    for solution in found:
        if any(u not in solution or solution[u].free_symbols for u in unknowns):
            return Case(active, "infinite", [])
        values = {u: solution[u] for u in unknowns}
        if any(v.has(RootOf) or count_ops(v) > base.MAX_SIZE for v in values.values()):
            return Case(active, "no_closed_form", [])
        numbers = [base._number(v) for v in values.values()]
        if any(abs(n.imag) > base.TOLERANCE for n in numbers) or any(v.has(IMAGINARY) for v in values.values()):
            continue
        point = tuple(base._tidy(values[v]) for v in variables)
        multipliers = {i: base._tidy(values[mus[i]]) for i in active}
        verdict, index = _verdict(problem, point, multipliers)
        out.append((point, multipliers, verdict, index))
    out.sort(key=lambda item: [base._number(c).real for c in item[0]])
    return Case(active, "ok" if out else "no_solution", out)


def _verdict(problem: Kkt, point: tuple[Expr, ...], multipliers: dict[int, Expr]) -> tuple[str, int | None]:
    """`accepted`, `multiplier` (a multiplier is negative) or `feasibility` (a constraint is violated), with its index."""
    at = dict(zip(problem.variables, point, strict=True))
    for i, mu in multipliers.items():
        if base._number(mu).real < -SLACK:
            return "multiplier", i
    for i, k in enumerate(problem.constraints):
        if i not in multipliers and base._number(k.g.subs(at) - k.c).real > SLACK:
            return "feasibility", i
    return "accepted", None


@dataclass
class Analysis:
    cases: list[Case]
    candidates: list[Candidate]
    status: str  # ok | none | no_closed_form | infinite


def _subsets(count: int) -> list[tuple[int, ...]]:
    return [subset for size in range(count + 1) for subset in combinations(range(count), size)]


def analyse(problem: Kkt) -> Analysis:
    cases = [_solve_case(problem, subset) for subset in _subsets(len(problem.constraints))]
    for status in ("no_closed_form", "infinite"):
        if any(case.status == status for case in cases):
            return Analysis(cases, [], status)
    candidates: list[Candidate] = []
    for n, case in enumerate(cases):
        for m, (point, multipliers, verdict, _) in enumerate(case.solutions):
            if verdict != "accepted" or any(all(base._equal_values(a, b) for a, b in zip(point, c.point, strict=True)) for c in candidates):
                continue
            candidates.append(Candidate(point, multipliers, base._tidy(problem.f.subs(dict(zip(problem.variables, point, strict=True)))), n, m))
    return Analysis(cases, candidates, "ok" if candidates else "none")


def best_index(problem: Kkt, candidates: list[Candidate]) -> int:
    values = [base._number(c.value).real for c in candidates]
    return values.index(max(values) if problem.goal == "max" else min(values))


def _curvature(expr: Expr, variables: tuple[Symbol, ...]) -> str:
    """`convex`, `concave` or `unknown`, decided from a Hessian made of numbers."""
    hessian = Matrix([[diff(expr, a, b) for b in variables] for a in variables])
    if any(entry.free_symbols for entry in hessian):
        return "unknown"
    a, b, d = (base._number(hessian[0, 0]).real, base._number(hessian[1, 1]).real, base._number(hessian.det()).real)
    if a >= 0 and b >= 0 and d >= -SLACK:
        return "convex"
    if a <= 0 and b <= 0 and d >= -SLACK:
        return "concave"
    return "unknown"


def _global(problem: Kkt) -> bool:
    """The candidates are global optima when f is concave (max) or convex (min) and every constraint is convex."""
    wanted = "concave" if problem.goal == "max" else "convex"
    return _curvature(problem.f, problem.variables) == wanted and all(_curvature(k.g, problem.variables) == "convex" for k in problem.constraints)


# ---------- the explanation ----------


def _names(active: tuple[int, ...], count: int) -> str:
    return r",\ ".join(f"g_{i + 1}" for i in active)


def _figure(problem: Kkt, analysis: Analysis, value_ids: dict[int, str]) -> dict:
    stub = SimpleNamespace(positive=False)
    shown = [base.Point(c.point, Integer(0), c.value, 0) for c in analysis.candidates]
    window = base._window(stub, shown)
    flat = {key: (float(low), float(high)) for key, (low, high) in window.items()}
    x, y = problem.variables
    grid = sample(problem.f, x, y, flat)
    finite = sorted(v for v in grid["values"] if v is not None)
    levels = [finite[int(q * (len(finite) - 1))] for q in (0.08, 0.25, 0.45, 0.65, 0.85)] if finite else []
    levels += [float(base._number(c.value).real) for c in analysis.candidates]
    contours = [{"grid": grid, "levels": sorted(set(levels)), "role": "level"}]
    contours += [{"grid": sample(k.g, x, y, flat), "levels": [k.c], "role": "constraint"} for k in problem.constraints]
    best = best_index(problem, analysis.candidates)
    points = []
    for n, c in enumerate(analysis.candidates):
        a, b = (base._number(v).real for v in c.point)
        points.append({"x": a, "y": b, "role": "optimum" if n == best else "point", "label": f"M_{n + 1}" if len(analysis.candidates) > 1 else "M", "value": value_ids[n]})
    labels = [s.name if len(s.name) == 1 else f"{s.name[0]}_{s.name[1:]}" for s in problem.variables]
    return plot("lag.kkt.figure", window, labels[0], labels[1], contours=contours, points=points)


def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    locale = options.get("locale", "fr")
    echoed = {
        "f": str(input.get("f", "")), "constraint": str(input.get("constraint", "")), "constraint2": str(input.get("constraint2", "")),
        "goal": problem.goal, "convention": input.get("convention", "plus"), "positive": False, "method": "kkt",
    }
    trace = Trace(PAGE, echoed, locale)
    variables = problem.variables
    count = len(problem.constraints)
    objective = f"{problem.name}{base._args(problem)}"
    args = base._args(problem)
    analysis = analyse(problem)

    trace.intro = [
        callout("hors-programme", "lag.kkt.offprogram"),
        paragraph(f"lag.kkt.intro.{problem.goal}"),
        math(rf"{objective} = {to_latex(problem.f)}"),
        math(base._cases([k.typed for k in problem.constraints]) if count > 1 else problem.constraints[0].typed),
    ]
    trace.summary = {"status": analysis.status, "method": "kkt", "goal": problem.goal, "variables": [v.name for v in variables], "points": []}

    # 1. The form and the conditions.
    first = trace.phase("form", "lag.kkt.phase.form")
    form = trace.step("lag.kkt_form", first)
    form.title = text("lag.kkt.step.form")
    form.concept("contrainte", "region-admissible")
    form.add(paragraph("lag.kkt.form.intro"))
    form.add(math(base._cases([rf"g_{i + 1}{args} = {to_latex(k.g)} \leq {to_latex(k.c)}" for i, k in enumerate(problem.constraints)])))
    if any(k.flipped for k in problem.constraints):
        form.add(callout("remark", "lag.kkt.form.flipped"))

    conditions = trace.step("lag.kkt_conditions", first)
    conditions.title = text("lag.kkt.step.conditions")
    conditions.concept("conditions-kkt", "lagrangien", "contrainte-active")
    conditions.add(paragraph(f"lag.kkt.conditions.intro.{problem.goal}"))
    mus = _mus()
    sign = "+" if problem.s > 0 else "-"
    terms = " ".join(f"{sign} {MU}_{i + 1}\\,(g_{i + 1} - c_{i + 1})" for i in range(count))
    conditions.add(math(rf"{base.LAGRANGIAN}{base.derivees.arguments((*variables, *[Symbol(f'mu_{i + 1}') for i in range(count)]))} = {problem.name} {terms}"))
    items = [rf"\nabla {problem.name} {sign} " + " ".join(f"{MU}_{i + 1}\\,\\nabla g_{i + 1}" if i == 0 else f"{sign} {MU}_{i + 1}\\,\\nabla g_{i + 1}" for i in range(count)) + " = 0"]
    items += [rf"{MU}_{i + 1} \geq 0" for i in range(count)]
    items += [rf"{MU}_{i + 1}\,(g_{i + 1} - c_{i + 1}) = 0" for i in range(count)]
    items += [rf"g_{i + 1} \leq c_{i + 1}" for i in range(count)]
    conditions.add(math(base._cases(items)))
    conditions.add(paragraph("lag.kkt.conditions.meaning"))
    conditions.add(callout("warning", "lag.kkt.regular"))

    # 2. The cases.
    second = trace.phase("cases", "lag.kkt.phase.cases")
    explain = trace.step("lag.kkt_cases", second)
    explain.title = text("lag.kkt.step.cases")
    explain.concept("complementarite")
    explain.add(paragraph("lag.kkt.cases.intro", count=tex(str(2**count))))
    case_steps = []
    coordinate_ids: dict[tuple[int, int], list[str]] = {}
    multiplier_ids: dict[tuple[int, int], dict[int, str]] = {}
    for n, case in enumerate(analysis.cases):
        step = trace.step("lag.kkt_case", second)
        case_steps.append(step)
        label = text("lag.kkt.case.title.none") if not case.active else text("lag.kkt.case.title", active=tex(_names(case.active, count)))
        step.title = label
        step.concept("contrainte-active")
        inactive = tuple(i for i in range(count) if i not in case.active)
        if not case.active:
            step.add(paragraph("lag.kkt.case.assume.none"))
        else:
            step.add(
                paragraph("lag.kkt.case.assume", active=tex(_names(case.active, count)), zero=tex(", ".join(f"{MU}_{i + 1} = 0" for i in inactive)))
                if inactive
                else paragraph("lag.kkt.case.assume.all", active=tex(_names(case.active, count)))
            )
        lagrangian = _lagrangian(problem, case.active, mus)
        rows = [f"{to_latex(diff(lagrangian, v))} = 0" for v in variables] + [f"{to_latex(problem.constraints[i].g)} = {to_latex(problem.constraints[i].c)}" for i in case.active]
        step.add(math(base._cases(rows)))
        if case.status != "ok":
            step.add(result(f"lag.kkt.case.{case.status}", tone="rejected"))
            continue
        for m, (point, multipliers, verdict, index) in enumerate(case.solutions):
            at = dict(zip(variables, point, strict=True))
            ids = [step.value(c, "lag_coordinate", derivation=f"{to_latex(v)} = {to_latex(c)}") for v, c in zip(variables, point, strict=True)]
            mu_ids = {i: step.value(mu, "lag_multiplier", derivation=rf"{MU}_{i + 1} = {to_latex(mu)}") for i, mu in multipliers.items()}
            coordinate_ids[(n, m)] = ids
            multiplier_ids[(n, m)] = mu_ids
            line = rf"{point_latex([trace.ref(i) for i in ids])}" + "".join(rf", \quad {MU}_{i + 1} = {trace.ref(v)}" for i, v in mu_ids.items())
            step.add(paragraph("lag.kkt.case.solution"), math(line, [*ids, *mu_ids.values()]))
            for i, mu_id in mu_ids.items():
                bad = multipliers[i] < 0
                step.add(paragraph("lag.kkt.check.multiplier_bad" if bad else "lag.kkt.check.multiplier", name=tex(f"{MU}_{i + 1}"), value=val(mu_id)))
            for i in inactive:
                shown = base._tidy(problem.constraints[i].g.subs(at))
                sid = step.value(shown, "kkt_constraint", derivation=rf"g_{i + 1}{point_latex(point)} = {to_latex(shown)}")
                bad = verdict == "feasibility" and index == i
                step.add(paragraph("lag.kkt.check.violated" if bad else "lag.kkt.check.respected", name=tex(f"g_{i + 1}"), value=val(sid), bound=tex(to_latex(problem.constraints[i].c))))
            step.add(result(f"lag.kkt.case.verdict.{verdict}", tone="result" if verdict == "accepted" else "rejected"))

    if analysis.status != "ok":
        key = analysis.status
        last = trace.step("lag.kkt_compare", second)
        last.title = text("lag.kkt.step.compare")
        last.add(result(f"lag.kkt.dead.{key}", tone="rejected"))
        trace.conclusion = [result(f"lag.kkt.conclusion.{key}", tone="rejected")]
        return trace.to_dict()

    # 3. The comparison.
    third = trace.phase("compare", "lag.kkt.phase.compare")
    compare = trace.step("lag.kkt_compare", third)
    compare.title = text("lag.kkt.step.compare")
    compare.concept("fonction-objectif")
    compare.add(paragraph("lag.kkt.compare.intro", name=tex(problem.name)))
    value_ids: dict[int, str] = {}
    for k, c in enumerate(analysis.candidates):
        at = dict(zip(variables, c.point, strict=True))
        value_ids[k] = compare.value(c.value, "objective_value", derivation=base._chain(f"{problem.name}{point_latex(c.point)}", base._substituted(problem.f, at), to_latex(c.value)))
    rows = []
    for k, c in enumerate(analysis.candidates):
        owner = (c.case, c.index)
        ids = coordinate_ids[owner]
        mu_list = ", ".join(f"{MU}_{i + 1} = {trace.ref(v)}" for i, v in multiplier_ids[owner].items()) or r"\text{—}"
        rows.append([cell(f"M_{{{k + 1}}}\\ {point_latex([trace.ref(i) for i in ids])}"), cell(_names(tuple(c.multipliers), count) or r"\varnothing"), cell(mu_list), cell(trace.ref(value_ids[k]))])
    best = best_index(problem, analysis.candidates)
    compare.add(table([words("lag.table.point"), words("lag.kkt.table.active"), words("lag.kkt.table.multipliers"), cell(objective)], rows, [{"row": best, "role": "result"}]))
    chosen = analysis.candidates[best]
    compare.add(paragraph(f"lag.kkt.compare.{problem.goal}", name=tex(problem.name), top=val(value_ids[best])))
    glob = _global(problem)
    compare.add(callout("remark" if glob else "warning", "lag.kkt.global.yes" if glob else f"lag.kkt.global.no.{problem.goal}"))
    compare.add(paragraph("lag.figure.intro"))
    compare.add(_figure(problem, analysis, value_ids))

    point = tex(point_latex(chosen.point))
    if chosen.multipliers:
        trace.conclusion = [result(f"lag.kkt.conclusion.{problem.goal}.boundary", name=tex(objective), point=point, value=val(value_ids[best]), active=tex(_names(tuple(chosen.multipliers), count)))]
    else:
        trace.conclusion = [result(f"lag.kkt.conclusion.{problem.goal}.interior", name=tex(objective), point=point, value=val(value_ids[best]))]
    trace.conclusion.append(paragraph("lag.kkt.conclusion.note"))

    # Checkpoints: the active constraints, the point, the multipliers, the value.
    trace.questions.append({
        "id": "active", "kind": "lag.kkt_active", "stepId": compare.id, "answerType": "choices", "decomposes": False,
        "prompt": text("lag.kkt.q.active"),
        "options": [*[{"id": str(i + 1), "latex": f"g_{i + 1} = c_{i + 1}"} for i in range(count)], {"id": "none", "key": "lag.kkt.option.none"}],
    })
    trace.questions.append({
        "id": "point", "kind": "lag.kkt_point", "stepId": compare.id, "answerType": "expressions", "decomposes": False, "prompt": text("lag.kkt.q.point"),
        "options": [{"id": v.name, "latex": to_latex(v)} for v in variables],
    })
    trace.questions.append({
        "id": "multipliers", "kind": "lag.kkt_multipliers", "stepId": compare.id, "answerType": "expressions", "decomposes": False, "prompt": text("lag.kkt.q.multipliers"),
        "options": [{"id": f"m{i + 1}", "latex": rf"{MU}_{i + 1}"} for i in range(count)],
    })
    trace.questions.append({
        "id": "value", "kind": "lag.kkt_value", "stepId": compare.id, "answerType": "expression", "decomposes": False,
        "prompt": text(f"lag.kkt.q.value.{problem.goal}", name=tex(objective)),
    })
    trace.summary["points"] = [
        {"point": [srepr(v) for v in c.point], "value": srepr(c.value), "active": sorted(c.multipliers), "multipliers": {str(i): srepr(m) for i, m in c.multipliers.items()}}
        for c in analysis.candidates
    ]
    trace.summary["best"] = best
    trace.summary["global"] = glob
    return trace.to_dict()


# ---------- practice ----------


def _typed(problem: Kkt, source: str, field: str) -> Expr:
    return parse_expression(source, field=field, names={v.name: v for v in problem.variables})


def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    analysis = analyse(problem)
    if analysis.status != "ok":
        raise InvalidInput("lag.check.unknown", field="kind")
    best = analysis.candidates[best_index(problem, analysis.candidates)]
    ties = [c for c in analysis.candidates if base._equal_values(c.value, best.value)]
    values = answer.get("values", {}) or {}

    if kind == "lag.kkt_active":
        selected = set(map(str, answer.get("selected", []) or []))
        if any(selected == ({str(i + 1) for i in c.multipliers} or {"none"}) for c in ties):
            return base._verdict("correct")
        return base._verdict("incorrect", "lag.kkt.check.active")
    if kind == "lag.kkt_point":
        given = [_typed(problem, str(values.get(v.name, "")), f"values.{v.name}") for v in problem.variables]
        if any(all(base._equal_values(g, p) for g, p in zip(given, c.point, strict=True)) for c in ties):
            return base._verdict("correct")
        return base._verdict("incorrect", "lag.kkt.check.point")
    if kind == "lag.kkt_multipliers":
        given = {i: _typed(problem, str(values.get(f"m{i + 1}", "")), f"values.m{i + 1}") for i in range(len(problem.constraints))}
        for c in ties:
            if all(base._equal_values(given[i], c.multipliers.get(i, Integer(0))) for i in given):
                return base._verdict("correct")
        wrong = [f"m{i + 1}" for i in given if not base._equal_values(given[i], best.multipliers.get(i, Integer(0)))]
        return base._verdict("incorrect", "lag.kkt.check.multipliers", wrong)
    if kind == "lag.kkt_value":
        given = _typed(problem, str(answer.get("value", "")), "value")
        if base._equal_values(given, best.value):
            return base._verdict("correct")
        return base._verdict("incorrect", "lag.kkt.check.value")
    raise InvalidInput("lag.check.unknown", field="kind")
